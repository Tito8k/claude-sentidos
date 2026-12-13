"""Motor web: UN hilo propio con un bucle asyncio y Playwright asíncrono.

El servidor MCP ejecuta cada herramienta en un hilo distinto del pool, y los objetos de Playwright síncrono solo
funcionan en el hilo que los creó. Aquí todo lo de Playwright vive en un único hilo; las herramientas le mandan
corutinas y esperan el resultado. Así el navegador persiste entre llamadas y las búsquedas corren en paralelo de verdad.
"""
import asyncio
import atexit
import threading

_loop = None
_hilo = None
_lock = threading.Lock()


def _arrancar():
    global _loop, _hilo
    with _lock:
        if _loop is not None:
            return
        listo = threading.Event()

        def correr():
            global _loop
            _loop = asyncio.new_event_loop()
            asyncio.set_event_loop(_loop)
            listo.set()
            _loop.run_forever()

        _hilo = threading.Thread(target=correr, name="sentidos-web", daemon=True)
        _hilo.start()
        listo.wait()


def ejecutar(coro, timeout: float = 120):
    """Ejecuta una corutina en el hilo del motor y devuelve su resultado (bloquea al que llama)."""
    _arrancar()
    return asyncio.run_coroutine_threadsafe(coro, _loop).result(timeout)


_estado = {"pw": None, "headless": None, "perfil": None}


async def playwright():
    if _estado["pw"] is None:
        from playwright.async_api import async_playwright
        _estado["pw"] = await async_playwright().start()
    return _estado["pw"]


async def navegador_headless():
    """Chromium headless compartido para búsquedas (sin perfil, sin sesiones del usuario)."""
    if _estado["headless"] is None:
        pw = await playwright()
        b = await pw.chromium.launch(headless=True)
        _estado["headless"] = await b.new_context(
            locale="es-ES",
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/131.0 Safari/537.36")
    return _estado["headless"]


async def _cerrar_todo():
    for k in ("perfil", "headless"):
        c = _estado.get(k)
        if c is not None:
            try:
                await c.close()
            except Exception:  # noqa: BLE001
                pass
            _estado[k] = None
    if _estado["pw"] is not None:
        await _estado["pw"].stop()
        _estado["pw"] = None


def cerrar():
    if _loop is not None:
        try:
            ejecutar(_cerrar_todo(), 30)
        except Exception:  # noqa: BLE001
            pass


atexit.register(cerrar)                                  # nunca dejar Chromium huérfano al salir
