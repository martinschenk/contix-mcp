#!/usr/bin/env python3
"""
contix, de cero a la factura en PDF (sin cuenta, sin tarjeta, sin dependencias).

    python3 quickstart.py                      # contra https://api.contix.es
    CONTIX_API=http://127.0.0.1:8000 python3 quickstart.py

Crea una cuenta de prueba (nada sale a la AEAT ni por correo, caduca en 30 días),
un cliente, una factura, la emite y guarda factura.pdf.
Solo biblioteca estándar de Python 3.8+.
"""
import json
import os
import sys
import urllib.error
import urllib.request

API = os.environ.get("CONTIX_API", "https://api.contix.es").rstrip("/") + "/api/v1"


def llamar(metodo, ruta, clave=None, cuerpo=None, binario=False):
    cab = {"Content-Type": "application/json"}
    if clave:
        cab["Authorization"] = f"Bearer {clave}"
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else (b"" if metodo == "POST" else None)
    req = urllib.request.Request(API + ruta, data=datos, headers=cab, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            crudo = r.read()
            return crudo if binario else json.loads(crudo)
    except urllib.error.HTTPError as e:
        sys.exit(f"{metodo} {ruta} -> {e.code}: {e.read().decode()[:300]}")


# 1. Cuenta de prueba: una llamada, sin registro. La clave solo sale aquí.
cuenta = llamar("POST", "/demo/cuenta")
clave = cuenta["api_key"]
print(f"1. cuenta {cuenta['tenant_id']} creada, caduca {cuenta['expires_at'][:10]}")

# 2. Cliente
cliente = llamar("POST", "/customers", clave, {
    "contact_name": "Empresa Ejemplo SL", "company_name": "Empresa Ejemplo SL",
    "country": "ES", "nif": "B84645654", "email": "facturas@ejemplo.es",
})
print(f"2. cliente {cliente['id']}")

# 3. Factura como borrador (los tipos e impuestos los eliges tú)
borrador = llamar("POST", "/invoices", clave, {
    "customer_id": cliente["id"], "invoice_type": "standard",
    "tax_rate": 21, "retention_rate": 0,
    "items": [{"description": "Desarrollo web, noviembre", "quantity": 1,
               "unit_price": "900", "calificacion_operacion": "S1", "impuesto": "01"}],
})
print(f"3. borrador {borrador['id']}, total {borrador['total']} €")

# 4. Emitir: asigna número correlativo y encadena la huella. Irreversible.
final = llamar("POST", f"/invoices/{borrador['id']}/finalize", clave)
print(f"4. emitida {final['invoice_number']}")

# 5. PDF
with open("factura.pdf", "wb") as f:
    f.write(llamar("GET", f"/invoices/{borrador['id']}/pdf", clave, binario=True))
print("5. factura.pdf guardada")
