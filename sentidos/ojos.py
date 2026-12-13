"""OJOS: capturar, resumir y medir imágenes EN LOCAL para que Claude reciba pocos píxeles y muchos datos.

Principio de economía: un modelo multimodal paga por cada imagen (≈ ancho·alto/750 tokens). Aquí se calcula todo lo
medible con OpenCV/Vision (gratis) y solo se le entrega a Claude una imagen reducida o una hoja de contacto anotada.
"""
import math
import os
import subprocess
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import motores, nativo

SALIDA = os.path.expanduser(os.environ.get("SENTIDOS_SALIDA", "~/.cache/claude-sentidos/salida"))


def _ruta(prefijo: str, ext: str = "png") -> str:
    os.makedirs(SALIDA, exist_ok=True)
    return os.path.join(SALIDA, "%s_%d.%s" % (prefijo, int(time.time() * 1000), ext))


def tokens_estimados(ancho: int, alto: int) -> int:
    """Costo aproximado de una imagen para Claude (documentado por Anthropic: ≈ px/750)."""
    return int(math.ceil(ancho * alto / 750))


def reducir(ruta: str, lado_max: int = 1024, salida: str | None = None) -> dict:
    im = Image.open(ruta).convert("RGB")
    a0 = im.size
    im.thumbnail((lado_max, lado_max))
    salida = salida or _ruta("reducida", "jpg")
    im.save(salida, quality=85)
    return {"ruta": salida, "original": a0, "reducida": im.size,
            "tokens_original": tokens_estimados(*a0), "tokens_reducida": tokens_estimados(*im.size)}


# ------------------------------------------------------------------------------------------------ captura
def _ventanas() -> list:
    import json
    r = subprocess.run([nativo.binario("ventanas")], capture_output=True, text=True)
    return json.loads(r.stdout or "[]")


def ventanas() -> list:
    """Ventanas visibles: app, título, id y posición (para capturar solo una)."""
    return motores.ventanas_windows() if motores.ES_WIN else _ventanas()


def capturar(app: str | None = None, titulo: str | None = None, region: tuple | None = None, lado_max: int = 1280) -> dict:
    """Captura la pantalla, una ventana (por app/título) o una región x,y,w,h. Devuelve ruta reducida + datos."""
    destino = _ruta("captura")
    info = {}
    if not motores.ES_MAC:
        if app or titulo:
            cand = [w for w in ventanas() if (not titulo or titulo.lower() in w["titulo"].lower()) and (not app or app.lower() in w["titulo"].lower())]
            if not cand:
                return {"error": "no hay ventana visible que coincida", "ventanas": [w["titulo"] for w in ventanas()][:20]}
            w = max(cand, key=lambda w: w["ancho"] * w["alto"])
            region, info["ventana"] = (w["x"], w["y"], w["ancho"], w["alto"]), w
        motores.capturar_mss(destino, region)
        info.update(reducir(destino, lado_max))
        info["original_ruta"] = destino
        return info
    cmd = ["screencapture", "-x", "-o"]
    if app or titulo:
        cand = [w for w in _ventanas() if (not app or app.lower() in w["app"].lower()) and (not titulo or titulo.lower() in w["titulo"].lower())]
        if not cand:
            return {"error": "no hay ventana visible que coincida", "ventanas": [(w["app"], w["titulo"]) for w in _ventanas()][:20]}
        w = max(cand, key=lambda w: w["ancho"] * w["alto"])
        cmd += ["-l", str(w["id"])]
        info["ventana"] = w
    elif region:
        cmd += ["-R", ",".join(str(int(v)) for v in region)]
    r = subprocess.run(cmd + [destino], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(destino):
        return {"error": "screencapture falló (¿permiso de Grabación de pantalla para la terminal?): " + r.stderr[-300:]}
    info.update(reducir(destino, lado_max))
    info["original_ruta"] = destino
    return info


# ------------------------------------------------------------------------------------------------ análisis barato
def describir(ruta: str, ocr: bool = True) -> dict:
    """Ficha numérica de una imagen: tamaño, nitidez, brillo, colores dominantes, densidad de bordes, texto (OCR)."""
    img = cv2.imread(ruta)
    if img is None:
        return {"error": "no se pudo leer " + ruta}
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    bordes = cv2.Canny(g, 80, 160)
    pequeña = cv2.resize(img, (64, int(64 * h / w) or 1)).reshape(-1, 3).astype(np.float32)
    k = min(5, len(pequeña))
    _, etiquetas, centros = cv2.kmeans(pequeña, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    cuenta = np.bincount(etiquetas.ravel(), minlength=k)
    colores = [{"hex": "#%02x%02x%02x" % tuple(int(c) for c in centros[i][::-1]), "pct": round(100 * cuenta[i] / cuenta.sum(), 1)}
               for i in np.argsort(-cuenta)]
    res = {"ancho": w, "alto": h, "tokens_si_se_envia": tokens_estimados(w, h),
           "brillo_medio": round(float(g.mean()), 1), "contraste": round(float(g.std()), 1),
           "nitidez": round(float(cv2.Laplacian(g, cv2.CV_64F).var()), 1),
           "densidad_bordes_pct": round(100 * float((bordes > 0).mean()), 2), "colores": colores}
    if ocr:
        t = motores.ocr(ruta)
        res["texto"] = [l["texto"] for l in t.get("lineas", [])]
    return res


def leer_texto(ruta: str, idiomas: str = "es-ES,en-US", motor: str = "auto") -> dict:
    """OCR local (Apple Vision en macOS, RapidOCR en Windows/Linux): líneas, confianza y caja en píxeles."""
    return motores.ocr(ruta, idiomas, motor)


def diferencias(a: str, b: str, umbral: int = 25, min_area: int = 30) -> dict:
    """Qué cambió entre dos imágenes: % de píxeles, cajas de las zonas cambiadas e imagen con las zonas marcadas."""
    A, B = cv2.imread(a), cv2.imread(b)
    if A is None or B is None:
        return {"error": "no se pudieron leer las imágenes"}
    if A.shape != B.shape:
        B = cv2.resize(B, (A.shape[1], A.shape[0]))
    d = cv2.absdiff(cv2.cvtColor(A, cv2.COLOR_BGR2GRAY), cv2.cvtColor(B, cv2.COLOR_BGR2GRAY))
    m = cv2.morphologyEx((d > umbral).astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    cajas = [dict(x=int(s[0]), y=int(s[1]), ancho=int(s[2]), alto=int(s[3]), area=int(s[4])) for s in stats[1:] if s[4] >= min_area]
    cajas.sort(key=lambda c: -c["area"])
    marcada = B.copy()
    for c in cajas[:30]:
        cv2.rectangle(marcada, (c["x"], c["y"]), (c["x"] + c["ancho"], c["y"] + c["alto"]), (0, 0, 255), 2)
    out = _ruta("diferencias", "jpg")
    cv2.imwrite(out, marcada)
    return {"cambio_pct": round(100 * float((m > 0).mean()), 2), "zonas": cajas[:30], "imagen": reducir(out, 1024)["ruta"]}


def similitud(a: str, b: str) -> dict:
    """Parecido entre dos vistas (p. ej. render vs foto/plano): silueta (IoU), bordes (Chamfer) y SSIM en gris."""
    A, B = cv2.imread(a, cv2.IMREAD_GRAYSCALE), cv2.imread(b, cv2.IMREAD_GRAYSCALE)
    if A is None or B is None:
        return {"error": "no se pudieron leer las imágenes"}
    N = 512
    A, B = cv2.resize(A, (N, N)), cv2.resize(B, (N, N))

    def silueta(x):
        fondo = np.median(np.r_[x[:5].ravel(), x[-5:].ravel(), x[:, :5].ravel(), x[:, -5:].ravel()])
        return np.abs(x.astype(int) - fondo) > 25
    sa, sb = silueta(A), silueta(B)
    iou = float((sa & sb).sum() / max(1, (sa | sb).sum()))
    ea, eb = cv2.Canny(A, 60, 140) > 0, cv2.Canny(B, 60, 140) > 0
    da = cv2.distanceTransform((~ea).astype(np.uint8), cv2.DIST_L2, 3)
    db = cv2.distanceTransform((~eb).astype(np.uint8), cv2.DIST_L2, 3)
    cham = (da[eb].mean() if eb.any() else N) / 2 + (db[ea].mean() if ea.any() else N) / 2
    bordes = float(max(0.0, 1 - cham / 20))
    mu_a, mu_b = cv2.GaussianBlur(A.astype(float), (11, 11), 1.5), cv2.GaussianBlur(B.astype(float), (11, 11), 1.5)
    va = cv2.GaussianBlur(A.astype(float) ** 2, (11, 11), 1.5) - mu_a ** 2
    vb = cv2.GaussianBlur(B.astype(float) ** 2, (11, 11), 1.5) - mu_b ** 2
    cov = cv2.GaussianBlur(A.astype(float) * B.astype(float), (11, 11), 1.5) - mu_a * mu_b
    c1, c2 = 6.5, 58.5
    ssim = float((((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (va + vb + c2))).mean())
    return {"puntaje": round(0.45 * iou + 0.35 * bordes + 0.2 * ssim, 3), "iou_silueta": round(iou, 3),
            "bordes": round(bordes, 3), "ssim": round(ssim, 3)}


def hoja_contacto(rutas: list, columnas: int = 4, ancho: int = 1400, titulos: list | None = None) -> dict:
    """Junta muchas imágenes en UNA (con números/títulos): Claude ve 12 imágenes por el precio de ~1."""
    ims = [Image.open(r).convert("RGB") for r in rutas]
    if not ims:
        return {"error": "sin imágenes"}
    filas = math.ceil(len(ims) / columnas)
    celda = ancho // columnas
    aspecto = float(np.median([im.height / im.width for im in ims]))     # celdas con la proporción real: sin blanco pagado
    alto_c = int(celda * aspecto) + 6
    hoja = Image.new("RGB", (ancho, filas * (alto_c + 22)), "white")
    d = ImageDraw.Draw(hoja)
    try:
        f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 15)
    except OSError:
        f = None
    for i, im in enumerate(ims):
        im.thumbnail((celda - 6, alto_c - 6))
        x, y = (i % columnas) * celda, (i // columnas) * (alto_c + 22)
        hoja.paste(im, (x + 3, y + 22))
        etiqueta = "%d" % (i + 1) + (" · " + titulos[i] if titulos and i < len(titulos) else "")
        d.text((x + 4, y + 3), etiqueta[:60], fill="black", font=f)
    out = _ruta("hoja", "jpg")
    hoja.save(out, quality=85)
    return {"ruta": out, "imagenes": len(ims), "tokens_hoja": tokens_estimados(*hoja.size),
            "tokens_si_fueran_sueltas": sum(tokens_estimados(*Image.open(r).size) for r in rutas)}


def recortar(ruta: str, x: int, y: int, ancho: int, alto: int, zoom: float = 2.0) -> dict:
    """Recorte ampliado de una zona: mirar el detalle sin pagar la imagen entera."""
    im = Image.open(ruta).convert("RGB").crop((x, y, x + ancho, y + alto))
    im = im.resize((int(ancho * zoom), int(alto * zoom)), Image.LANCZOS)
    out = _ruta("recorte")
    im.save(out)
    return {"ruta": out, "tamaño": im.size, "tokens": tokens_estimados(*im.size)}


def rejilla(ruta: str, paso: int = 50) -> dict:
    """Superpone una rejilla numerada en píxeles: para leer coordenadas exactas de una imagen (planos, interfaces)."""
    im = Image.open(ruta).convert("RGB")
    d = ImageDraw.Draw(im)
    for x in range(0, im.width, paso):
        d.line([(x, 0), (x, im.height)], fill=(255, 0, 0) if x % (paso * 2) == 0 else (255, 160, 160))
        d.text((x + 2, 2), str(x), fill=(200, 0, 0))
    for y in range(0, im.height, paso):
        d.line([(0, y), (im.width, y)], fill=(0, 0, 255) if y % (paso * 2) == 0 else (160, 160, 255))
        d.text((2, y + 2), str(y), fill=(0, 0, 200))
    out = _ruta("rejilla")
    im.save(out)
    return {"ruta": out}
