"""Prepara n8n para el panel web.

1. Crea (una sola vez) la clave del panel en panel/.token. Ese archivo no se sube al repositorio.
2. Crea o actualiza en n8n la credencial "Token del panel web" (Header Auth, encabezado X-Panel-Token)
   con esa clave. La clave queda cifrada dentro de n8n y nunca en el JSON de los flujos.
3. Con --flujos, importa y publica los dos flujos generados en n8n_agentes/.

Uso (con la consola en la carpeta del repositorio):
    python panel/configurar_n8n.py --flujos
Despues hay que reiniciar n8n para que las entradas web queden activas.
"""
import json
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
ARCHIVO_TOKEN = AQUI / ".token"
CREDENCIAL_ID = "PanelWebToken001"  # el mismo id que usan build_agente_*.py
FLUJOS = [
    ("Be8j3flihDvE2tMl", RAIZ / "n8n_agentes" / "agente_gestor_inventarios.json"),
    ("xW2L40lDsBNxvgBR", RAIZ / "n8n_agentes" / "agente_cotizador_proveedores.json"),
]


def n8n(*args):
    comando = ["n8n.cmd" if os.name == "nt" else "n8n", *args]
    r = subprocess.run(comando, capture_output=True, text=True, timeout=180)
    salida = (r.stdout + r.stderr).strip()
    if r.returncode != 0:
        raise SystemExit(f"Fallo: {' '.join(args)}\n{salida[-1500:]}")
    return salida


def token():
    if not ARCHIVO_TOKEN.exists():
        ARCHIVO_TOKEN.write_text(secrets.token_urlsafe(32), encoding="utf-8")
        print("Clave nueva del panel creada en", ARCHIVO_TOKEN)
    return ARCHIVO_TOKEN.read_text(encoding="utf-8").strip()


def credencial(valor):
    datos = [{"id": CREDENCIAL_ID, "name": "Token del panel web", "type": "httpHeaderAuth",
              "data": {"name": "X-Panel-Token", "value": valor}}]
    fd, ruta = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(datos, f)
        n8n("import:credentials", f"--input={ruta}")
    finally:
        os.remove(ruta)  # el archivo temporal tenia la clave en claro
    print("Credencial 'Token del panel web' lista en n8n.")


def flujos():
    for wid, archivo in FLUJOS:
        n8n("import:workflow", f"--input={archivo}")
        n8n("publish:workflow", f"--id={wid}")
        print("Importado y publicado:", archivo.name)


if __name__ == "__main__":
    credencial(token())
    if "--flujos" in sys.argv:
        flujos()
    print("Listo. Reinicia n8n para que las entradas web del panel queden activas.")
