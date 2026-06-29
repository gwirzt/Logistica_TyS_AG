"""
debug_api.py - Script de diagnóstico del error 500 en /users/create
"""
import requests
from datetime import datetime

BASE_URL = "http://localhost:8000"

now = datetime.now()
fmt = now.strftime("%H%M")
admin_password = "logiports" + fmt
print(f"Hora: {now.strftime('%H:%M')} | Password: {admin_password}")

# Login admin
r = requests.post(
    BASE_URL + "/api/v1/auth/login",
    json={"username": "admin", "password": admin_password}
)
print(f"Login status: {r.status_code}")
token = r.json()["access_token"]
print(f"Token OK: {token[:30]}...")

# Crear usuario - ver respuesta cruda
r2 = requests.post(
    BASE_URL + "/api/v1/users/create",
    json={"username": "usuario_test2", "password": "TestPass123", "email": "test2@empresa.com"},
    headers={"Authorization": "Bearer " + token}
)
print(f"Create status: {r2.status_code}")
print(f"Create text: {r2.text[:1000]}")
