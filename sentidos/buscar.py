"""BÚSQUEDA web rapidísima y barata: varias consultas EN PARALELO (pestañas del mismo Chromium headless) y solo
título, URL y fragmento, sin tokens de imagen. Prueba DuckDuckGo y, si no da resultados, Bing. Sin API key, sin
credenciales, sin tocar el perfil con sesiones del usuario."""
import asyncio
import time
import urllib.parse

from . import _motor

_JS = r"""
(motor) => {
  const out = [], vistos = new Set();
  const push = (a, s) => {
    if (!a) return;
    let u = a.href || '';
    try { const q = new URL(u).searchParams.get('uddg'); if (q) u = q; } catch (e) {}
    if (!u.startsWith('http') || vistos.has(u) || /duckduckgo\.com|bing\.com\/(ck|aclick)/.test(u)) return;
    vistos.add(u);
    out.push({titulo: (a.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 140), url: u,
              fragmento: (s ? s.innerText : '').trim().replace(/\s+/g, ' ').slice(0, 280)});
  };
  if (motor === 'ddg') {
    document.querySelectorAll('article[data-testid=result], .result').forEach(r =>
      push(r.querySelector('a[data-testid=result-title-a], a.result__a, h2 a'),
           r.querySelector('[data-result=snippet], .result__snippet')));
  } else {
    document.querySelectorAll('li.b_algo').forEach(r => push(r.querySelector('h2 a'), r.querySelector('.b_caption p, p')));
  }
  return out;
}
"""

_MOTORES = (
    ("ddg", "https://duckduckgo.com/?ia=web&q="),
    ("bing", "https://www.bing.com/search?setlang=es&q="),
)


async def _una(consulta: str, n: int, motores=None) -> dict:
    ctx = await _motor.navegador_headless()
    for nombre, base in (motores or _MOTORES):
        pag = await ctx.new_page()
        try:
            await pag.route("**/*", lambda r: r.abort() if r.request.resource_type in ("image", "media", "font")
                            else r.continue_())                       # más rápido: sin imágenes ni fuentes
            await pag.goto(base + urllib.parse.quote(consulta), wait_until="domcontentloaded", timeout=20000)
            try:
                await pag.wait_for_selector("article[data-testid=result], li.b_algo, .result", timeout=6000)
            except Exception:  # noqa: BLE001
                pass
            res = (await pag.evaluate(_JS, nombre))[:n]
        except Exception:  # noqa: BLE001
            res = []
        finally:
            await pag.close()
        if res:
            return {"consulta": consulta, "motor": nombre, "resultados": res}
    return {"consulta": consulta, "motor": None, "resultados": [], "error": "sin resultados (¿sin conexión o bloqueo?)"}


async def _todas(consultas, n, motores=None):
    return await asyncio.gather(*(_una(q, n, motores) for q in consultas))


def buscar(consultas, n: int = 8, motores=None) -> dict:
    """Una o varias búsquedas a la vez. Devuelve {consulta: [{titulo, url, fragmento}, ...]} y el tiempo total."""
    if isinstance(consultas, str):
        consultas = [consultas]
    t = time.time()
    rs = _motor.ejecutar(_todas(list(consultas)[:10], n, motores), timeout=90)
    return {"segundos": round(time.time() - t, 2),
            "resultados": {r["consulta"]: (r["resultados"] or r.get("error")) for r in rs},
            "motor": {r["consulta"]: r["motor"] for r in rs}}
