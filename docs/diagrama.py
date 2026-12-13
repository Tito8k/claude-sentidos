"""docs/arquitectura.png: cómo encaja claude-sentidos."""
import os
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 1600, 900
im = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(im)
F = lambda s, b=False: ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial%s.ttf" % (" Bold" if b else ""), s)  # noqa: E731
TINTA, GRIS, AZUL, VERDE, NAR = "#1f1f1f", "#6b6b6b", "#257de0", "#00876a", "#c4561c"


def caja(x, y, w, h, titulo, lineas, color, fondo="#ffffff"):
    d.rounded_rectangle([x, y, x + w, y + h], radius=16, fill=fondo, outline=color, width=3)
    d.text((x + 18, y + 14), titulo, font=F(22, True), fill=color)
    for i, l in enumerate(lineas):
        d.text((x + 18, y + 52 + i * 27), l, font=F(17), fill=TINTA)


def flecha(x0, y0, x1, y1, txt="", color=GRIS, arriba=True):
    d.line([(x0, y0), (x1, y1)], fill=color, width=3)
    import math
    a = math.atan2(y1 - y0, x1 - x0)
    for s in (-1, 1):
        d.line([(x1, y1), (x1 - 14 * math.cos(a + s * 0.45), y1 - 14 * math.sin(a + s * 0.45))], fill=color, width=3)
    if txt:
        d.text(((x0 + x1) / 2 - len(txt) * 3.6, (y0 + y1) / 2 - (26 if arriba else -8)), txt, font=F(15), fill=color)


d.text((40, 28), "claude-sentidos · cómo funciona", font=F(34, True), fill=TINTA)
d.text((40, 76), "El trabajo pesado se hace en tu equipo; al modelo solo le llega lo esencial (JSON compacto + imágenes reducidas).",
       font=F(19), fill=GRIS)

caja(40, 170, 300, 250, "Claude", ["Claude Code, Claude Desktop", "u otro cliente MCP", "", "pide números primero,", "píxeles solo si hace falta"], AZUL, "#f2f7fe")
flecha(340, 260, 470, 260, "llamada (MCP)", AZUL)
flecha(470, 330, 340, 330, "JSON compacto", VERDE, arriba=False)

caja(470, 140, 560, 640, "Servidor «sentidos» (29 herramientas)", [], TINTA, "#fafafa")
mods = [("Ojos", "capturar · OCR · diferencias · similitud · hoja de contacto", AZUL),
        ("Oídos", "grabar · volumen/silencios/golpes · transcribir (Whisper)", AZUL),
        ("Vídeo", "entender_video: voz + cara + cortes + rótulos + hoja", AZUL),
        ("Navegador para IA", "texto + índice numerado · clic(n) · solo_cambios", VERDE),
        ("Búsqueda rápida", "hasta 10 consultas en paralelo, solo título/URL/fragmento", VERDE)]
for i, (t, s, c) in enumerate(mods):
    y = 200 + i * 112
    d.rounded_rectangle([495, y, 1005, y + 92], radius=12, fill="#ffffff", outline=c, width=2)
    d.text((515, y + 12), t, font=F(20, True), fill=c)
    d.text((515, y + 50), s, font=F(15), fill=TINTA)

caja(1130, 140, 430, 330, "Motores locales (gratis)", ["OpenCV · numpy · PyAV", "Whisper (faster-whisper, CPU)", "Apple Vision / Speech (macOS)",
     "RapidOCR (Windows/Linux)", "Swift: ventanas, OCR, voz", "mss · screencapture", "", "nada sale de tu equipo"], NAR, "#fff7f2")
flecha(1005, 330, 1130, 330, "", NAR)
caja(1130, 560, 430, 220, "Chromium propio (Playwright)", ["perfil persistente: login 1 vez", "por sitio, hecho por ti", "no lee otros navegadores",
     "no escribe contraseñas"], VERDE, "#f0faf6")
flecha(1005, 650, 1130, 650, "", VERDE)
d.text((40, 820), "Ejemplo: un vídeo de 3 min → ~2 640 tokens con sentidos vs ~54 000 con vídeo nativo a 1 fps · 24/24 vs 4/24 respuestas (benchmark/)",
       font=F(18, True), fill=TINTA)
im.save(os.path.join(AQUI, "arquitectura.png"))
print("ok")
