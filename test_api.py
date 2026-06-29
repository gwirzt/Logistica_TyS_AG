"""
test_api.py
-----------
Script de prueba rápida de la API.
Ejecutar con: python test_api.py
La API debe estar corriendo en http://localhost:8000
"""

import requests
from datetime import datetime

BASE_URL = "http://localhost:8000"

# ── Calcular contraseña dinámica del admin ───────────────────────────────────
now = datetime.now()
admin_password = f"logiports{now.strftime('%H%M')}"
print(f"\n{'='*55}")
print(f"  TEST API - Logística TyS AG")
print(f"{'='*55}")
print(f"  Hora actual : {now.strftime('%H:%M')}")
print(f"  Contraseña  : {admin_password}")
print(f"{'='*55}\n")

# ── Test 1: Health check ─────────────────────────────────────────────────────
print("TEST 1: Health check GET /")
r = requests.get(f"{BASE_URL}/")
print(f"  Status: {r.status_code}")
print(f"  Body  : {r.json()}\n")

# ── Test 2: Login Admin ──────────────────────────────────────────────────────
print("TEST 2: Login Admin POST /api/v1/auth/login")
r = requests.post(
    f"{BASE_URL}/api/v1/auth/login",
    json={"username": "admin", "password": admin_password}
)
print(f"  Status: {r.status_code}")
data = r.json()
print(f"  Role  : {data.get('role')}")
print(f"  Token : {data.get('access_token', 'ERROR')[:50]}...\n")

admin_token = data.get("access_token")

# ── Test 3: Crear usuario (con token admin) ──────────────────────────────────
print("TEST 3: Crear usuario POST /api/v1/users/create")
r = requests.post(
    f"{BASE_URL}/api/v1/users/create",
    json={
        "username": "usuario_prueba",
        "password": "TestPass123",
        "email": "prueba@empresa.com"
    },
    headers={"Authorization": f"Bearer {admin_token}"}
)
print(f"  Status: {r.status_code}")
print(f"  Body  : {r.json()}\n")

# ── Test 4: Login usuario estándar ───────────────────────────────────────────
print("TEST 4: Login usuario estándar POST /api/v1/auth/login")
r = requests.post(
    f"{BASE_URL}/api/v1/auth/login",
    json={"username": "usuario_prueba", "password": "TestPass123"}
)
print(f"  Status: {r.status_code}")
data = r.json()
print(f"  Role  : {data.get('role')}")
print(f"  Token : {data.get('access_token', 'ERROR')[:50]}...\n")

# ── Test 5: Crear usuario sin token (debe fallar 403) ────────────────────────
print("TEST 5: Crear usuario SIN token (debe fallar 401/403)")
r = requests.post(
    f"{BASE_URL}/api/v1/users/create",
    json={"username": "otro_usuario", "password": "Pass123"}
)
print(f"  Status: {r.status_code} (esperado: 403)\n")

print("="*55)
print("  Todos los tests completados")
print("="*55)
