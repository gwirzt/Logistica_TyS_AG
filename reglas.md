# Especificación Técnica: API REST con FastAPI, JWT y Contraseña Dinámica

Este documento sirve como contexto y guía de referencia para la generación y desarrollo de una API REST utilizando Python y FastAPI. El objetivo es proporcionar una estructura base sólida, siguiendo las mejores prácticas de la industria, con un mecanismo de autenticación personalizado.

---
## 🏗️ Arquitectura General
- **Patrón**: Arquitectura Orientada a Eventos (EDA) interna (Pub/Sub asíncrono).
- **Flujo**: API -> Event Bus -> Subscribers -> Database.
- **Estilo**: Código limpio, asíncrono y documentado exhaustivamente.

## 1. Arquitectura y Reglas Generales

- **Framework:** FastAPI (Python 3.10+).
- **Protocolo de Endpoints:** Todos los endpoints operativos de la lógica de negocio deben implementarse exclusivamente mediante el método **POST**.
- **Autenticación:** Mediante tokens **JWT (JSON Web Tokens)** transmitidos en la cabecera `Authorization: Bearer <token>`.

---

## 2. Sistema de Autenticación y Seguridad

### 2.1. Gestión de Usuarios
La API debe manejar dos tipos de roles/usuarios:
1. **Usuarios Estándar:** Autenticación clásica mediante usuario y contraseña almacenados de forma segura (ej. utilizando `passlib` con `bcrypt`).
2. **Superusuario (Admin):** Un usuario administrador con lógica de validación de contraseña dinámica.

### 2.2. Lógica de Contraseña Dinámica (Superusuario)
El superusuario (`admin`) no tiene una contraseña estática en la base de datos. Su contraseña se calcula dinámicamente en el servidor en el instante exacto del intento de login utilizando el tiempo del sistema.
- **Formato de la contraseña:** `logiports+HHMM`
  - Donde `HH` representa la hora actual en formato de 24 horas (00-23).
  - Donde `MM` representa los minutos actuales (00-59).
- **Margen de Tolerancia (Recomendado):** Para evitar fallos por desincronización de segundos entre el cliente y el servidor, la validación debe aceptar la combinación del minuto actual y, opcionalmente, del minuto inmediatamente anterior (ventana de 60-120 segundos).

---

## 3. Estructura de Archivos Recomendada (Buenas Prácticas)

Para mantener un código limpio, mantenible y escalable, se adopta la siguiente estructura de directorio:

app/
├── core/
│   ├── config.py          # Configuración del entorno (Pydantic Settings)
│   └── security.py        # Lógica de hashing, JWT y validación dinámica de Admin
├── models/
│   └── user.py            # Modelos de base de datos / Entidades
├── schemas/
│   ├── auth.py            # Esquemas Pydantic para Login y Tokens
│   └── response.py        # Esquemas genéricos de respuestas POST
├── api/
│   ├── endpoints/
│   │   ├── auth.py        # Endpoint de Login (POST /api/v1/auth/login)
│   │   └── business.py    # Endpoints de negocio (Todos por POST)
│   └── deps.py            # Dependencias comunes (get_current_user, etc.)
└── main.py                # Punto de entrada de la aplicación FastAPI

# el desarrollo debe contener todas los datos criticos en un archivo .env ( direcciones ip, usuario de db, password, etc )

# comenzaremos el desarrollo con una base de datos SQLite y cambiaremos depues a mssqlserevr 

# el cambio de ua base a otra se tomara respcato a una variable en el archivo .env que define donde se conecta, por lo que al cambiar esta variable puede cambiar de coneccion TIPO_SERVIDOR = SQLITE/MSQLSERVER deben contener el .env las dos cadenas de coneccion y sus datos

# Cada vez que se avabza en el desarrollo necesito que crees dos docuemntos

## 1) documento tecnico de lo realizado hasta el momento y que revises constantemente depues de leer este, que la documentacion este actulizada

## 2) documeto de usuario , como el usuario debe accder a la API y que funcionalidades tiene para el. tambien debe ser actualizado constantemente



# Cada vez que solicite el esatdo actual quiero que crees, de no existir , o modifiques el archivo estado_actual.md ( documento markdown ) con la fecha es las funcionalidades que tiene la api y que no esten ya reflejadas en dicho archivo 