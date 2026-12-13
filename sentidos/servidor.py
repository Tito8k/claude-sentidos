"""Servidor MCP «sentidos»: ojos y oídos económicos para Claude.

Cada herramienta hace el trabajo pesado en local y devuelve JSON compacto + rutas de imágenes ya reducidas.
Claude solo «mira» (Read de la ruta, o la herramienta `ver`) cuando los números no bastan.
"""
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver import Image as ImagenMCP

from . import buscar as _buscar, navegador as _nav, oidos, ojos, video

mcp = MCPServer(
    "sentidos",
    instructions=(
        "Ojos y oídos locales y baratos. Regla de economía: pide primero NÚMEROS (describir, diferencias, similitud, "
        "analizar_audio, analizar_video) y mira píxeles solo cuando haga falta, con imágenes reducidas, recortes o "
        "hojas de contacto. Nunca envíes capturas a tamaño completo."
    ),
)


@mcp.tool()
def ventanas() -> list:
    """Lista las ventanas visibles (app, título, id, posición)."""
    return ojos.ventanas()


@mcp.tool()
def capturar(app: str = "", titulo: str = "", region: str = "", lado_max: int = 1280) -> dict:
    """Captura la pantalla, una ventana (por nombre de app y/o título) o una región «x,y,ancho,alto». Devuelve la ruta
    de una versión reducida y cuántos tokens costaría mirarla."""
    reg = tuple(int(v) for v in region.split(",")) if region else None
    return ojos.capturar(app or None, titulo or None, reg, lado_max)


@mcp.tool()
def describir(ruta: str, ocr: bool = True) -> dict:
    """Ficha numérica de una imagen (brillo, nitidez, colores dominantes, bordes, texto OCR) sin gastar tokens de imagen."""
    return ojos.describir(ruta, ocr)


@mcp.tool()
def leer_texto(ruta: str, idiomas: str = "es-ES,en-US", motor: str = "auto") -> dict:
    """OCR local (Apple Vision en macOS, RapidOCR en Windows): líneas con confianza y caja en píxeles."""
    return ojos.leer_texto(ruta, idiomas, motor)


@mcp.tool()
def diferencias(antes: str, despues: str, umbral: int = 25) -> dict:
    """Qué cambió entre dos imágenes: % de cambio, cajas de las zonas y una imagen con las zonas marcadas."""
    return ojos.diferencias(antes, despues, umbral)


@mcp.tool()
def similitud(a: str, b: str) -> dict:
    """Parecido entre dos vistas (render vs foto/plano): IoU de silueta, bordes (Chamfer), SSIM y puntaje 0–1."""
    return ojos.similitud(a, b)


@mcp.tool()
def hoja_contacto(rutas: list[str], columnas: int = 4, titulos: list[str] | None = None) -> dict:
    """Une varias imágenes en una sola numerada: ver muchas por el costo de una."""
    return ojos.hoja_contacto(rutas, columnas, titulos=titulos)


@mcp.tool()
def recortar(ruta: str, x: int, y: int, ancho: int, alto: int, zoom: float = 2.0) -> dict:
    """Recorte ampliado de una zona para ver un detalle sin pagar la imagen entera."""
    return ojos.recortar(ruta, x, y, ancho, alto, zoom)


@mcp.tool()
def rejilla(ruta: str, paso: int = 50) -> dict:
    """Rejilla numerada en píxeles sobre la imagen, para leer coordenadas exactas."""
    return ojos.rejilla(ruta, paso)


@mcp.tool()
def ver(ruta: str, lado_max: int = 768) -> ImagenMCP:
    """Devuelve la imagen REDUCIDA para mirarla (usa lado_max bajo: 512–768 suele bastar)."""
    r = ojos.reducir(ruta, lado_max)
    return ImagenMCP(path=r["ruta"])


@mcp.tool()
def microfonos() -> str:
    """Micrófonos disponibles (índices para grabar)."""
    return oidos.dispositivos()


@mcp.tool()
def grabar_audio(segundos: float = 10, microfono: str = "0") -> dict:
    """Graba del micrófono y devuelve el análisis (volumen, silencios, golpes, tono)."""
    return oidos.grabar(segundos, microfono)


@mcp.tool()
def analizar_audio(ruta: str, espectrograma: bool = False) -> dict:
    """Audio (o el audio de un vídeo) → volumen por segundo, silencios, golpes, tono dominante, espectrograma opcional."""
    return oidos.analizar(ruta, espectrograma)


@mcp.tool()
def transcribir(ruta: str, idioma: str = "es", modelo: str = "small", motor: str = "whisper") -> dict:
    """Voz (audio o vídeo) → texto con tiempos por palabra, 100 % local con Whisper (modelo tiny/base/small/medium).
    motor='apple' usa Apple Speech en macOS."""
    return oidos.transcribir(ruta, idioma, modelo, motor)


@mcp.tool()
def analizar_video(ruta: str, max_clave: int = 12) -> dict:
    """Vídeo → movimiento por segundo, cortes de escena, hoja de fotogramas clave y mapa de calor del movimiento."""
    return video.analizar(ruta, max_clave)


@mcp.tool()
def entender_video(ruta: str, idioma: str = "es", modelo: str = "small", max_clave: int = 8, vocabulario: str = "") -> dict:
    """TODO-EN-UNO para un vídeo (ideal: persona hablando): transcripción con tiempos, palabras/min, pausas, énfasis,
    cara (presencia, plano, posición), movimiento, cortes, texto en pantalla y UNA hoja de fotogramas clave.
    `vocabulario`: nombres propios o jerga para que la transcripción los acierte."""
    return video.entender(ruta, idioma, modelo, max_clave, vocabulario)


@mcp.tool()
def fotograma(ruta: str, segundo: float) -> dict:
    """Un fotograma exacto de un vídeo."""
    return video.fotograma(ruta, segundo)


# ------------------------------------------------------------------------------------ NAVEGADOR y BÚSQUEDA
@mcp.tool()
def buscar_web(consultas: list[str], n: int = 8) -> dict:
    """Búsqueda web rapidísima: hasta 10 consultas EN PARALELO; devuelve título, URL y fragmento (sin imágenes)."""
    return _buscar.buscar(consultas, n)


@mcp.tool()
def web_iniciar_sesion(url: str) -> dict:
    """Abre el navegador de la IA VISIBLE en la página de login para que el usuario entre UNA vez; la sesión queda en
    el perfil propio y después la IA opera sola. No toca otros navegadores ni escribe contraseñas."""
    return _nav.iniciar_sesion(url)


@mcp.tool()
def web_abrir(url: str, con_texto: bool = True) -> dict:
    """Abre una URL: devuelve texto + índice NUMERADO de controles + tokens_aprox vs tokens_si_fuera_captura."""
    return _nav.abrir(url, con_texto)


@mcp.tool()
def web_leer(con_texto: bool = True, solo_cambios: bool = False, max_controles: int = 120) -> dict:
    """Relee la página. solo_cambios=True devuelve solo las líneas nuevas desde la última lectura (lo más barato)."""
    return _nav.leer(con_texto, solo_cambios, max_controles)


@mcp.tool()
def web_clic(n: int, solo_cambios: bool = True) -> dict:
    """Clic en el control n del índice; devuelve lo que cambió (o la página nueva)."""
    return _nav.clic(n, True, solo_cambios)


@mcp.tool()
def web_escribir(n: int, texto: str, enter: bool = False) -> dict:
    """Escribe texto en el campo n; enter=True para enviar. (Contraseñas: las escribe el usuario.)"""
    return _nav.escribir(n, texto, enter)


@mcp.tool()
def web_seleccionar(n: int, opcion: str) -> dict:
    """Elige una opción (texto o valor) en el desplegable n."""
    return _nav.seleccionar(n, opcion)


@mcp.tool()
def web_subir_archivo(n: int, rutas: list[str]) -> dict:
    """Adjunta archivos locales al campo de archivo n (o al botón que abre el selector)."""
    return _nav.subir_archivo(n, rutas)


@mcp.tool()
def web_tecla(nombre: str) -> dict:
    """Pulsa una tecla en la página: Enter, Escape, Tab, PageDown, ArrowDown…"""
    return _nav.tecla(nombre)


@mcp.tool()
def web_atras() -> dict:
    """Vuelve a la página anterior."""
    return _nav.atras()


@mcp.tool()
def web_buscar_en_pagina(consulta: str, contexto: int = 1) -> dict:
    """Busca texto en la página actual y devuelve solo las líneas que coinciden (para páginas largas)."""
    return _nav.buscar_en_pagina(consulta, contexto)


@mcp.tool()
def web_captura(pagina_entera: bool = False) -> dict:
    """Captura reducida de la página: solo cuando el texto no basta (gráficos, mapas, captchas visuales)."""
    return _nav.captura(pagina_entera)


@mcp.tool()
def web_sesiones() -> dict:
    """Dominios con sesión guardada en el perfil del navegador de la IA (sin mostrar cookies)."""
    return _nav.sesiones()


def main():
    mcp.run()


if __name__ == "__main__":
    main()
