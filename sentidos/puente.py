"""Puente local del navegador para IA: mantiene la ventana (y la sesión) viva entre llamadas cuando no se usa como
servidor MCP. Escucha SOLO en 127.0.0.1 y exige un token aleatorio guardado en un archivo con permisos 600.

    sentidos-web                 # arranca (deja la ventana abierta)
    curl -s 127.0.0.1:8765 -H "X-Token: $(cat ~/.cache/claude-sentidos/puente.token)" \\
         -d '{"fn": "abrir", "args": {"url": "https://example.org"}}'
"""
import json
import os
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import buscar, navegador

PUERTO = int(os.environ.get("SENTIDOS_PUERTO", "8765"))
TOKEN_RUTA = os.path.expanduser("~/.cache/claude-sentidos/puente.token")
FUNCIONES = {"abrir": navegador.abrir, "leer": navegador.leer, "clic": navegador.clic, "escribir": navegador.escribir,
             "seleccionar": navegador.seleccionar, "subir_archivo": navegador.subir_archivo, "tecla": navegador.tecla, "atras": navegador.atras,
             "buscar_en_pagina": navegador.buscar_en_pagina, "captura": navegador.captura,
             "iniciar_sesion": navegador.iniciar_sesion, "sesiones": navegador.sesiones, "buscar": buscar.buscar}


def main():
    os.makedirs(os.path.dirname(TOKEN_RUTA), exist_ok=True)
    token = secrets.token_urlsafe(24)
    fd = os.open(TOKEN_RUTA, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.write(fd, token.encode())
    os.close(fd)

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.headers.get("X-Token") != token:
                self.send_response(403)
                self.end_headers()
                return
            try:
                pet = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                res = FUNCIONES[pet["fn"]](**pet.get("args", {}))
                cod = 200
            except Exception as e:  # noqa: BLE001
                res, cod = {"error": "%s: %s" % (type(e).__name__, e)}, 500
            cuerpo = json.dumps(res, ensure_ascii=False).encode()
            self.send_response(cod)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", PUERTO), H)
    print("puente listo en 127.0.0.1:%d" % PUERTO, flush=True)
    try:
        srv.serve_forever()
    finally:
        navegador.cerrar()


if __name__ == "__main__":
    main()
