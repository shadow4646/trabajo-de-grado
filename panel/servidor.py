"""Servidor del panel web de compras e inventario.

Sirve la interfaz (carpeta web/) y le pasa las ordenes a los dos agentes de n8n por sus entradas web
(webhooks panel-inventarios y panel-proveedores), con la clave de panel/.token. Solo usa la biblioteca
estandar de Python y escucha solo en el equipo local (127.0.0.1).

Uso:
    python panel/servidor.py            # abre http://127.0.0.1:8090
Variables opcionales: PANEL_PUERTO (8090), PANEL_N8N_URL (http://127.0.0.1:5678),
PANEL_INFORMES (carpeta de informes de n8n, por defecto ~/.n8n-files/informes).
"""
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
WEB = AQUI / "web"
RESULTADOS = AQUI / "resultados"  # resultados guardados para volver a verlos sin repetir la consulta (no se suben)
PUERTO = int(os.environ.get("PANEL_PUERTO", "8090"))
N8N = os.environ.get("PANEL_N8N_URL", "http://127.0.0.1:5678").rstrip("/")
INFORMES = Path(os.environ.get("PANEL_INFORMES", str(Path.home() / ".n8n-files" / "informes")))
BUSCADOR = os.environ.get("PANEL_SEARXNG_URL", "http://127.0.0.1:8888")
MAX_CUERPO = 16 * 1024
TIEMPO = {"inventario": 300, "proveedores": 1200}
TIPOS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".svg": "image/svg+xml", ".png": "image/png", ".md": "text/markdown; charset=utf-8", ".csv": "text/csv; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".ico": "image/x-icon",
         ".woff2": "font/woff2"}
NOMBRE_SEGURO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,150}\.(html|md|csv|json)$")
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
# Los informes HTML de los agentes traen su propio estilo en linea; se abren aislados (sandbox) y sin ningun script
CSP_INFORME = ("default-src 'none'; style-src 'unsafe-inline'; img-src data: https:; frame-ancestors 'none'; base-uri 'none'; "
               "sandbox allow-popups allow-popups-to-escape-sandbox")


def leer_token():
    archivo = AQUI / ".token"
    return archivo.read_text(encoding="utf-8").strip() if archivo.exists() else ""


class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    """La clave del panel nunca debe viajar a otro destino por una redireccion."""

    def redirect_request(self, *args, **kwargs):
        return None


ABRIR = urllib.request.build_opener(SinRedirecciones)


def limpiar(texto, maximo=300):
    """Una sola linea, sin caracteres de control, con largo maximo."""
    t = "".join(" " if unicodedata.category(c)[0] == "C" else c for c in str(texto or ""))
    return re.sub(r"\s+", " ", t).strip()[:maximo]


def mes_valido(mes):
    m = re.fullmatch(r"(20\d{2})-(0[1-9]|1[0-2])", str(mes or ""))
    return m.group(0) if m else None


def solicitud_proveedores(d):
    """Arma el texto que entiende el agente de proveedores a partir del formulario."""
    producto = limpiar(d.get("producto"), 150)
    if not producto:
        return None
    modo = "profunda" if d.get("modo") == "profunda" else "rapida"
    partes = [f"{modo}: {producto}"]
    for campo, plantilla in (("especificacion", "{}"), ("cantidad_pedido", "{} por pedido"), ("cantidad_anual", "{} al ano")):
        valor = limpiar(d.get(campo), 150)
        if valor:
            partes.append(plantilla.format(valor))
    ciudad = limpiar(d.get("ciudad"), 60) or "Bogota"
    partes.append(f"destino {ciudad}, Colombia")
    venta = {"mayor": "al por mayor", "detal": "al detal"}.get(d.get("venta"))
    if venta:
        partes.append(venta)
    return ", ".join(partes)


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:50] or "consulta"


def llamar_n8n(ruta, texto, tiempo):
    token = leer_token()
    if not token:
        raise RuntimeError("Falta la clave del panel (panel/.token). Corre: python panel/configurar_n8n.py --flujos")
    cuerpo = json.dumps({"chatInput": texto}).encode("utf-8")
    req = urllib.request.Request(f"{N8N}/webhook/{ruta}", data=cuerpo, method="POST",
                                 headers={"Content-Type": "application/json", "X-Panel-Token": token})
    try:
        with ABRIR.open(req, timeout=tiempo) as r:
            datos = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise RuntimeError("n8n no tiene activa la entrada del panel. Importa y publica los flujos y reinicia n8n.")
        if e.code in (401, 403):
            raise RuntimeError("n8n rechazo la clave del panel. Vuelve a correr panel/configurar_n8n.py.")
        raise RuntimeError(f"n8n respondio con el error {e.code}.")
    except urllib.error.URLError:
        raise RuntimeError("No se pudo conectar con n8n. Revisa que este encendido.")
    except TimeoutError:
        raise RuntimeError("La consulta tardo demasiado y se corto.")
    if isinstance(datos, list):
        datos = datos[0] if datos else {}
    return datos


def guardar_resultado(nombre, datos):
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / nombre).write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")


def estado_servicio(url, tiempo=3):
    try:
        with ABRIR.open(urllib.request.Request(url, method="GET"), timeout=tiempo) as r:
            return r.status == 200
    except Exception:
        return False


def listar(carpeta, patron):
    if not carpeta.exists():
        return []
    salida = []
    for f in carpeta.iterdir():
        if f.is_file() and NOMBRE_SEGURO.match(f.name) and re.search(patron, f.name):
            salida.append({"nombre": f.name, "fecha": datetime.fromtimestamp(f.stat().st_mtime).isoformat(timespec="minutes"),
                           "bytes": f.stat().st_size})
    return sorted(salida, key=lambda x: x["fecha"], reverse=True)


class Panel(BaseHTTPRequestHandler):
    server_version = "PanelCompras"
    sys_version = ""

    # ---------- utilidades ----------
    def log_message(self, formato, *args):
        sys.stderr.write("%s %s\n" % (datetime.now().strftime("%H:%M:%S"), formato % args))

    def host_permitido(self):
        # Evita que una pagina externa use el panel mediante un nombre que apunte a 127.0.0.1 (rebinding de DNS)
        return self.headers.get("Host", "") in (f"127.0.0.1:{PUERTO}", f"localhost:{PUERTO}")

    def enviar(self, codigo, cuerpo, tipo="application/json; charset=utf-8", extra=None, csp=CSP):
        if isinstance(cuerpo, (dict, list)):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        elif isinstance(cuerpo, str):
            cuerpo = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", csp)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(cuerpo)

    def error(self, codigo, mensaje):
        self.enviar(codigo, {"ok": False, "error": mensaje})

    def archivo(self, ruta, descarga=False, csp=CSP):
        tipo = TIPOS.get(ruta.suffix.lower(), "application/octet-stream")
        extra = {"Content-Disposition": f'attachment; filename="{ruta.name}"'} if descarga else None
        if ruta.suffix.lower() in (".md", ".csv", ".json") and not descarga:
            tipo = "text/plain; charset=utf-8"
        self.enviar(200, ruta.read_bytes(), tipo, extra, csp)

    # ---------- GET ----------
    def do_GET(self):
        if not self.host_permitido():
            return self.error(403, "Host no permitido")
        ruta, _, consulta = self.path.partition("?")
        if ruta == "/api/estado":
            return self.enviar(200, {
                "ok": True, "n8n": estado_servicio(f"{N8N}/healthz"), "buscador": estado_servicio(f"{BUSCADOR}/healthz"),
                "clave": bool(leer_token()), "informes": len(listar(INFORMES, r".")), "hora": datetime.now().isoformat(timespec="seconds"),
            })
        if ruta == "/api/historial":
            return self.enviar(200, {"ok": True, "resultados": listar(RESULTADOS, r"\.json$"), "informes": listar(INFORMES, r"\.(html|csv)$")})
        m = re.fullmatch(r"/api/resultado/([^/]+)", ruta)
        if m:
            nombre = m.group(1)
            if not NOMBRE_SEGURO.match(nombre) or not nombre.endswith(".json") or not (RESULTADOS / nombre).is_file():
                return self.error(404, "Resultado no encontrado")
            return self.enviar(200, (RESULTADOS / nombre).read_bytes())
        m = re.fullmatch(r"/informes/([^/]+)", ruta)
        if m:
            nombre = m.group(1)
            if not NOMBRE_SEGURO.match(nombre) or not (INFORMES / nombre).is_file():
                return self.error(404, "Informe no encontrado")
            return self.archivo(INFORMES / nombre, descarga="descargar=1" in consulta, csp=CSP_INFORME)
        if ruta in ("/", "/index.html"):
            return self.archivo(WEB / "index.html")
        m = re.fullmatch(r"/([a-z0-9_-]+\.(css|js|svg|png|ico|woff2))", ruta)
        if m and (WEB / m.group(1)).is_file():
            return self.archivo(WEB / m.group(1))
        return self.error(404, "No encontrado")

    # ---------- POST ----------
    def do_POST(self):
        if not self.host_permitido():
            return self.error(403, "Host no permitido")
        origen = self.headers.get("Origin")
        if origen and origen not in (f"http://127.0.0.1:{PUERTO}", f"http://localhost:{PUERTO}"):
            return self.error(403, "Origen no permitido")
        # Exigir JSON obliga a que un sitio ajeno pase por una verificacion previa del navegador, que este servidor no aprueba
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return self.error(415, "Se espera JSON")
        try:
            largo = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            largo = -1
        if largo < 0:
            return self.error(400, "Longitud no valida")
        if largo > MAX_CUERPO:
            return self.error(413, "Solicitud demasiado grande")
        try:
            d = json.loads(self.rfile.read(largo) or b"{}")
            if not isinstance(d, dict):
                raise ValueError
        except ValueError:
            return self.error(400, "JSON no valido")

        ruta = self.path.partition("?")[0]
        t0 = time.time()
        try:
            if ruta == "/api/inventario":
                mes = mes_valido(d.get("mes"))
                if not mes:
                    return self.error(400, "Mes no valido (AAAA-MM)")
                r = llamar_n8n("panel-inventarios", f"informe de {mes}", TIEMPO["inventario"])
                nombre = f"inventario_{mes}.json"
            elif ruta == "/api/proveedores":
                texto = solicitud_proveedores(d)
                if not texto:
                    return self.error(400, "Indica el producto")
                r = llamar_n8n("panel-proveedores", texto, TIEMPO["proveedores"])
                r["solicitud"] = texto
                nombre = f"proveedores_{date.today().isoformat()}_{slug(d.get('producto', ''))}_{'profunda' if d.get('modo') == 'profunda' else 'rapida'}.json"
            else:
                return self.error(404, "No encontrado")
        except RuntimeError as e:
            return self.error(502, str(e))
        r["segundos"] = round(time.time() - t0, 1)
        if r.get("panel"):
            guardar_resultado(nombre, r)
            r["guardado"] = nombre
        self.enviar(200, {"ok": True, **r})


def main():
    servidor = ThreadingHTTPServer(("127.0.0.1", PUERTO), Panel)
    print(f"Panel de compras e inventario: http://127.0.0.1:{PUERTO}  (n8n: {N8N}). Ctrl+C para salir.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
