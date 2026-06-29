import requests
import random
import json
from datetime import datetime, timedelta

# ==========================================
# CONFIGURACIÓN DEL ENTORNO
# ==========================================
# Reemplaza 'https://tu-api.com' por el dominio real de tu servidor
BASE_URL = "http://localhost:8000" 
ENDPOINT = "/api/v1/fuel/tickets"
URL_COMPLETA = f"{BASE_URL}{ENDPOINT}"

# Coloca aquí tu token JWT (sin la palabra 'Bearer ', solo el token)
JWT_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsInJvbGUiOiJhZG1pbiIsImV4cCI6MTc4MTI5NDg3Nn0.RYWqan5q_T-YBG1aDbw3Py1q0oQwP_YnkI9YeNqc7iY" 

# ==========================================
# DATOS SIMULADOS PARA GENERACIÓN
# ==========================================
ESTACIONES = [
    {"cuit": "30-12345678-9", "nombre": "YPF San Martín", "direccion": "Av. San Martín 1234, Buenos Aires"},
    {"cuit": "30-98765432-1", "nombre": "Shell Centro", "direccion": "Av. Corrientes 567, Buenos Aires"},
    {"cuit": "30-11112222-3", "nombre": "Axion Norte", "direccion": "Ruta 9 Km 45, Escobar"},
    {"cuit": "30-44445555-6", "nombre": "Puma Sur", "direccion": "Av. Mitre 890, Avellaneda"},
    {"cuit": "30-66667777-8", "nombre": "YPF Ruta 2", "direccion": "Ruta 2 Km 120, Chascomús"},
    {"cuit": "30-99990000-1", "nombre": "Gulf Oeste", "direccion": "Acceso Oeste Km 30, Moreno"}
]

NOMBRES = ["Juan Pérez", "María González", "Carlos López", "Ana Martínez", "Diego Fernández", "Laura Gómez"]
PATENTES = ["AB123CD", "CD456EF", "AA999ZZ", "AE777XX", "AF111BB", "AD222CC"]

def generar_tickets(cantidad=100):
    """Genera una lista de tickets con valores calculados dinámicamente."""
    tickets = []
    fecha_base = datetime.now()
    
    precio_base_litro = 850.0  # Precio neto por litro simulado
    
    for i in range(1, cantidad + 1):
        litros = round(random.uniform(50.0, 300.0), 2)
        importe_neto = round(litros * precio_base_litro, 2)
        imp_internos = round(importe_neto * 0.15, 2) # 15% simulado
        iva = round(importe_neto * 0.21, 2)          # 21% simulado
        total = round(importe_neto + imp_internos + iva, 2)
        
        # Simular variación en fecha/hora
        fecha_hora_ticket = fecha_base - timedelta(minutes=random.randint(1, 1440))
        
        ticket = {
            "numero_ticket": f"0001-{str(i).zfill(8)}",
            "cuil_conductor": f"{random.choice(['20', '27'])}-{random.randint(10000000, 99999999)}-{random.randint(0, 9)}",
            "nombre_conductor": random.choice(NOMBRES),
            "patente_tractor": random.choice(PATENTES),
            "fecha_hora": fecha_hora_ticket.strftime("%Y-%m-%dT%H:%M:%S"),
            "tipo_combustible": "GAS OIL",
            "litros": litros,
            "importe_neto": importe_neto,
            "imp_internos": imp_internos,
            "iva": iva,
            "total": total
        }
        tickets.append(ticket)
        
    return tickets

def enviar_lotes():
    """Genera los lotes por estación y los envía al endpoint."""
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {JWT_TOKEN}"
    }

    print(f"Iniciando envío a {URL_COMPLETA}...\n")

    for index, estacion in enumerate(ESTACIONES):
        print(f"--- Procesando Estación {index + 1}/6: {estacion['nombre']} ---")
        
        # 1. Armar el payload JSON (El lote)
        payload = {
            "cuit_estacion": estacion["cuit"],
            "nombre_estacion": estacion["nombre"],
            "direccion_estacion": estacion["direccion"],
            "tickets": generar_tickets(100) # Genera 100 tickets
        }

        # 2. Enviar el POST request
        try:
            response = requests.post(URL_COMPLETA, json=payload, headers=headers)
            
            # 3. Evaluar respuesta
            if response.status_code in [200, 201]:
                print(f"✅ Éxito! Lote de {estacion['nombre']} enviado correctamente. (Status: {response.status_code})")
            else:
                print(f"❌ Error al enviar lote de {estacion['nombre']}. Status: {response.status_code}")
                print(f"Detalle: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"🚨 Error de conexión al intentar enviar el lote de {estacion['nombre']}: {e}")
            
        print("-" * 50)

if __name__ == "__main__":
    if JWT_TOKEN == "AQUI_TU_TOKEN_JWT" or BASE_URL == "https://tu-api.com":
        print("⚠️ ATENCIÓN: Recuerda configurar tu BASE_URL y JWT_TOKEN dentro del script antes de ejecutarlo.")
    else:
        enviar_lotes()
        print("Finalizó el proceso de envío de lotes.")