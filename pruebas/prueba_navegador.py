"""Prueba del navegador de la IA SIN internet (página local), llamando por el servidor MCP desde hilos distintos."""
import asyncio
import json
import os
import pathlib
import sys

os.environ.setdefault("SENTIDOS_PERFIL", os.path.join(os.path.dirname(__file__), ".perfil_prueba"))
from sentidos import _motor, servidor  # noqa: E402

URL = pathlib.Path(__file__).parent.joinpath("web", "pagina.html").resolve().as_uri()


async def llamar(nombre, **kw):
    r = await servidor.mcp.call_tool(nombre, kw)
    bloques = r[0] if isinstance(r, tuple) else getattr(r, "content", r)
    return json.loads(bloques[0].text)


def idx(controles, clave):
    return int(next(c for c in controles if clave in c).split("]")[0][1:])


async def main():
    ok = {}
    r = await llamar("web_abrir", url=URL)
    ok["abrir"] = r["titulo"] == "Tienda de prueba" and "257 peldaños" in r["texto"]
    ok["ahorro_tokens"] = r["tokens_aprox"] < r["tokens_si_fuera_captura"]["pantalla"]
    ok["contraseña_sin_valor"] = any("password" in c for c in r["controles"])
    n_q, n_pw, n_sel, n_of = idx(r["controles"], "search"), idx(r["controles"], "password"), idx(r["controles"], "select"), idx(r["controles"], "Ver ofertas")
    r = await llamar("web_escribir", n=n_q, texto="lámpara", enter=True)          # 2.ª llamada: otro hilo
    ok["escribir_enter"] = "Buscaste: lámpara" in r.get("cambios", "")
    ok["solo_cambios_barato"] = "257 peldaños" not in r.get("cambios", "")
    r = await llamar("web_escribir", n=n_pw, texto="secreto")
    ok["no_escribe_contraseñas"] = "error" in r
    r = await llamar("web_seleccionar", n=n_sel, opcion="Azul")
    ok["seleccionar"] = "error" not in r
    r = await llamar("web_clic", n=n_of)
    ok["clic"] = "Clic en ofertas" in r.get("cambios", "")
    r = await llamar("web_buscar_en_pagina", consulta="peldaños")
    ok["buscar_en_pagina"] = r["coincidencias"] == 1
    r = await llamar("web_sesiones")
    ok["sesiones"] = "dominios" in r
    return ok


ok = asyncio.run(main())
print(json.dumps(ok, ensure_ascii=False, indent=1))
if not all(ok.values()):
    _motor.cerrar()
    sys.exit(1)


# búsqueda en paralelo, SIN internet: un «buscador» local con la estructura de resultados de Bing
from sentidos import buscar  # noqa: E402

URL_B = pathlib.Path(__file__).parent.joinpath("web", "resultados_bing.html").resolve().as_uri() + "?q="
r = buscar.buscar(["uno", "dos", "tres", "cuatro"], n=2, motores=[("bing", URL_B)])
ok_b = {"buscar_paralelo": len(r["resultados"]) == 4 and all(isinstance(v, list) and len(v) == 2 for v in r["resultados"].values()),
        "buscar_campos": r["resultados"]["uno"][0]["url"] == "https://modelcontextprotocol.io/",
        "buscar_rapido": r["segundos"] < 10}
_motor.cerrar()
print(json.dumps(dict(ok_b, segundos=r["segundos"]), ensure_ascii=False))
sys.exit(0 if all(ok_b.values()) else 1)
