"""NAVEGADOR para IA, económico. Chromium propio con PERFIL PERSISTENTE: el usuario inicia sesión UNA vez por sitio
en la ventana de este navegador; la sesión queda en el perfil y después la IA opera sola.

Economía de tokens: cada página se devuelve como TEXTO + índice NUMERADO de controles (enlaces, botones, campos); la IA
actúa por número. `solo_cambios=True` devuelve solo lo nuevo desde la lectura anterior. Cada respuesta trae
`tokens_aprox` y `tokens_si_fuera_captura` para ver el ahorro.

Seguridad: no lee ni copia cookies/credenciales de otros navegadores; no escribe en campos de contraseña (el login lo
hace el usuario a mano); `sesiones()` lista dominios, nunca valores de cookies.
"""
import difflib
import math
import os
import re

from . import _motor

PERFIL = os.path.expanduser(os.environ.get("SENTIDOS_PERFIL", "~/.cache/claude-sentidos/perfil-navegador"))
VIEWPORT = {"width": 1280, "height": 900}
_ultimo = {"url": None, "texto": ""}


async def _ctx(visible: bool | None = None):
    """Contexto persistente; si cambia el modo (visible/headless) se reabre con el mismo perfil (las sesiones siguen)."""
    est = _motor._estado
    quiero = visible if visible is not None else (est.get("perfil_visible") or os.environ.get("SENTIDOS_WEB_VISIBLE") == "1")
    if est.get("perfil") is not None and est.get("perfil_visible") == quiero:
        return est["perfil"]
    if est.get("perfil") is not None:
        await est["perfil"].close()
    pw = await _motor.playwright()
    os.makedirs(PERFIL, exist_ok=True)
    est["perfil"] = await pw.chromium.launch_persistent_context(
        PERFIL, headless=not quiero, viewport=VIEWPORT, locale="es-ES",
        args=["--disable-blink-features=AutomationControlled"])
    est["perfil_visible"] = quiero
    if not est["perfil"].pages:
        await est["perfil"].new_page()
    return est["perfil"]


async def _pag():
    c = await _ctx()
    return c.pages[-1]


_JS_INDICE = r"""
(max) => {
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const txt = el => (el.getAttribute('aria-label') || el.innerText || el.getAttribute('placeholder') ||
                     el.getAttribute('title') || el.getAttribute('name') || el.getAttribute('alt') || '')
                    .trim().replace(/\s+/g, ' ').slice(0, 80);
  document.querySelectorAll('[data-ia]').forEach(e => e.removeAttribute('data-ia'));
  let n = 0; const items = [];
  const sel = 'a[href], button, input:not([type=hidden]), textarea, select, summary, [role=button], [role=link], ' +
              '[role=tab], [role=menuitem], [role=checkbox], [role=switch], [contenteditable=true]';
  for (const el of document.querySelectorAll(sel)) {
    if (!vis(el)) continue;
    const tag = el.tagName.toLowerCase();
    const tipo = tag === 'input' ? (el.type || 'text') : (el.getAttribute('role') || tag);
    el.setAttribute('data-ia', ++n);
    if (n <= max) items.push({n, tipo, texto: txt(el), valor: tipo === 'password' ? '' : (el.value || '').slice(0, 50),
                              marcado: el.checked === true});
  }
  const h = [...document.querySelectorAll('h1,h2,h3')].filter(vis).map(e => e.innerText.trim().slice(0, 100));
  return {url: location.href, titulo: document.title, encabezados: h.slice(0, 20), controles: items, total: n,
          texto: (document.body ? document.body.innerText : '').replace(/[ \t]+/g, ' ').replace(/\n{3,}/g, '\n\n').trim()};
}
"""


def _tok(s: str) -> int:
    return int(math.ceil(len(s) / 3.8))


async def _evaluar(pag, js, arg=None, intentos=4):
    """evaluate tolerante a navegaciones en curso (redirecciones, recargas): espera la carga y reintenta."""
    for i in range(intentos):
        try:
            return await pag.evaluate(js, arg) if arg is not None else await pag.evaluate(js)
        except Exception as e:  # noqa: BLE001
            if i == intentos - 1 or "context was destroyed" not in str(e) and "navigat" not in str(e).lower():
                raise
            try:
                await pag.wait_for_load_state("domcontentloaded", timeout=15000)
            except Exception:  # noqa: BLE001
                pass
            await pag.wait_for_timeout(400)


async def _resumen(pag, con_texto=True, solo_cambios=False, max_controles=120, max_texto=6000):
    d = await _evaluar(pag, _JS_INDICE, max_controles)
    ctr = []
    for c in d["controles"]:
        etq = c["texto"] or c["valor"] or "(sin texto)"
        extra = " =«%s»" % c["valor"] if c["valor"] and c["tipo"] in ("text", "search", "email", "url", "textarea", "number") else ""
        if c["marcado"]:
            extra += " ✓"
        ctr.append("[%d] %s: %s%s" % (c["n"], c["tipo"], etq, extra))
    out = {"url": d["url"], "titulo": d["titulo"], "encabezados": d["encabezados"], "controles": ctr}
    if d["total"] > max_controles:
        out["controles_ocultos"] = d["total"] - max_controles
    texto = d["texto"]
    if con_texto:
        if solo_cambios and _ultimo["url"] == d["url"] and _ultimo["texto"]:
            nuevas = [l[2:] for l in difflib.ndiff(_ultimo["texto"].splitlines(), texto.splitlines()) if l.startswith("+ ")]
            out["cambios"] = "\n".join(nuevas)[:max_texto] or "(sin cambios de texto)"
        else:
            out["texto"] = texto[:max_texto] + ("…[recortado; usa buscar_en_pagina]" if len(texto) > max_texto else "")
    _ultimo.update(url=d["url"], texto=texto)
    alto = await _evaluar(pag, "document.documentElement.scrollHeight")
    out["tokens_aprox"] = _tok(str(out))
    out["tokens_si_fuera_captura"] = {"pantalla": math.ceil(VIEWPORT["width"] * VIEWPORT["height"] / 750),
                                      "pagina_entera": math.ceil(VIEWPORT["width"] * max(alto, VIEWPORT["height"]) / 750)}
    return out


async def _esperar(pag):
    try:
        await pag.wait_for_load_state("domcontentloaded", timeout=15000)
    except Exception:  # noqa: BLE001
        pass
    await pag.wait_for_timeout(500)


# ------------------------------------------------------------------------------------------------ API pública (síncrona)
def abrir(url: str, con_texto: bool = True) -> dict:
    """Abre una URL y devuelve texto + índice numerado de controles."""
    if not re.match(r"^[a-z]+://", url):
        url = "https://" + url

    async def f():
        pag = await _pag()
        await pag.goto(url, wait_until="domcontentloaded", timeout=45000)
        await _esperar(pag)
        return await _resumen(pag, con_texto)
    return _motor.ejecutar(f())


def leer(con_texto: bool = True, solo_cambios: bool = False, max_controles: int = 120) -> dict:
    """Relee la página actual. solo_cambios=True: solo las líneas nuevas desde la lectura anterior (muy barato)."""
    async def f():
        return await _resumen(await _pag(), con_texto, solo_cambios, max_controles)
    return _motor.ejecutar(f())


async def _elemento(pag, n):
    el = await pag.query_selector('[data-ia="%d"]' % n)
    if el is None:
        await _evaluar(pag, _JS_INDICE, 10 ** 6)
        el = await pag.query_selector('[data-ia="%d"]' % n)
    return el


def clic(n: int, con_texto: bool = True, solo_cambios: bool = True) -> dict:
    """Clic en el control n; devuelve la página resultante (por defecto solo lo que cambió)."""
    async def f():
        pag = await _pag()
        ctx = await _ctx()
        antes = len(ctx.pages)
        el = await _elemento(pag, n)
        if el is None:
            return {"error": "no existe el control %d; usa leer()" % n}
        try:
            await el.click(timeout=8000)
        except Exception:  # noqa: BLE001
            await el.evaluate("e => e.click()")
        await _esperar(pag)
        if len(ctx.pages) > antes:                                         # abrió pestaña nueva: seguir en ella
            pag = ctx.pages[-1]
            await _esperar(pag)
        return await _resumen(pag, con_texto, solo_cambios)
    return _motor.ejecutar(f())


def escribir(n: int, texto: str, enter: bool = False) -> dict:
    """Escribe en el campo n (enter=True envía). No escribe en campos de contraseña: el login lo hace el usuario."""
    async def f():
        pag = await _pag()
        el = await _elemento(pag, n)
        if el is None:
            return {"error": "no existe el campo %d" % n}
        if (await el.get_attribute("type") or "").lower() == "password":
            return {"error": "campo de contraseña: escríbela tú en la ventana (usa web_iniciar_sesion)"}
        await el.fill(texto)
        if enter:
            await el.press("Enter")
            await _esperar(pag)
        return await _resumen(pag, con_texto=enter, solo_cambios=True)
    return _motor.ejecutar(f())


def seleccionar(n: int, opcion: str) -> dict:
    """Elige una opción (por texto o valor) en el desplegable n."""
    async def f():
        pag = await _pag()
        el = await _elemento(pag, n)
        if el is None:
            return {"error": "no existe el control %d" % n}
        try:
            await el.select_option(label=opcion)
        except Exception:  # noqa: BLE001
            await el.select_option(value=opcion)
        return await _resumen(pag, con_texto=False)
    return _motor.ejecutar(f())


def subir_archivo(n: int, rutas) -> dict:
    """Adjunta uno o varios archivos locales al campo de archivo n (o al botón que abre el selector de archivos)."""
    rutas = [rutas] if isinstance(rutas, str) else list(rutas)
    for r in rutas:
        if not os.path.isfile(os.path.expanduser(r)):
            return {"error": "no existe el archivo " + r}
    rutas = [os.path.expanduser(r) for r in rutas]

    async def f():
        pag = await _pag()
        el = await _elemento(pag, n)
        if el is None:
            return {"error": "no existe el control %d" % n}
        if (await el.get_attribute("type") or "") == "file":
            await el.set_input_files(rutas)
        else:
            async with pag.expect_file_chooser(timeout=8000) as fc:
                await el.click()
            await (await fc.value).set_files(rutas)
        await _esperar(pag)
        return await _resumen(pag, con_texto=True, solo_cambios=True)
    return _motor.ejecutar(f())


def tecla(nombre: str) -> dict:
    """Pulsa una tecla en la página (Enter, Escape, Tab, PageDown, ArrowDown…)."""
    async def f():
        pag = await _pag()
        await pag.keyboard.press(nombre)
        await _esperar(pag)
        return await _resumen(pag, con_texto=True, solo_cambios=True)
    return _motor.ejecutar(f())


def atras() -> dict:
    async def f():
        pag = await _pag()
        await pag.go_back()
        await _esperar(pag)
        return await _resumen(pag, con_texto=False)
    return _motor.ejecutar(f())


def buscar_en_pagina(consulta: str, contexto: int = 1, max_res: int = 20) -> dict:
    """Líneas de la página que contienen `consulta` (sin mayúsculas/acentos importantes), con `contexto` líneas alrededor."""
    async def f():
        pag = await _pag()
        texto = await pag.evaluate("document.body ? document.body.innerText : ''")
        ls = [l.strip() for l in texto.splitlines() if l.strip()]
        q = consulta.lower()
        res = []
        for i, l in enumerate(ls):
            if q in l.lower():
                res.append(" ⏎ ".join(ls[max(0, i - contexto): i + contexto + 1])[:400])
            if len(res) >= max_res:
                break
        return {"consulta": consulta, "coincidencias": len(res), "lineas": res}
    return _motor.ejecutar(f())


def captura(pagina_entera: bool = False) -> dict:
    """Captura PNG reducida (solo cuando el texto no basta: un gráfico, un mapa, un captcha visual)."""
    from .ojos import _ruta, reducir

    async def f():
        pag = await _pag()
        ruta = _ruta("web", "png")
        await pag.screenshot(path=ruta, full_page=pagina_entera)
        return reducir(ruta, 1024)
    return _motor.ejecutar(f())


def iniciar_sesion(url: str) -> dict:
    """Abre la ventana VISIBLE en la página de login para que el usuario entre UNA vez; la sesión queda en el perfil."""
    async def f():
        await _ctx(visible=True)
        pag = await _pag()
        await pag.goto(url if re.match(r"^[a-z]+://", url) else "https://" + url, wait_until="domcontentloaded")
        await _esperar(pag)
        r = await _resumen(pag, con_texto=False)
        r["nota"] = "Inicia sesión tú en la ventana. Luego la IA sigue sola con la sesión guardada en el perfil."
        return r
    return _motor.ejecutar(f())


def sesiones() -> dict:
    """Dominios con cookies en el perfil de la IA (nunca muestra valores)."""
    async def f():
        c = await _ctx()
        return {"perfil": PERFIL, "dominios": sorted({ck["domain"].lstrip(".") for ck in await c.cookies()})}
    return _motor.ejecutar(f())


def cerrar() -> dict:
    _motor.cerrar()
    return {"ok": True}
