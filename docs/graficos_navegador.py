"""Imágenes del navegador para IA: docs/navegador_tokens.png (benchmark) y docs/navegador_demo.png (qué recibe la IA).
Requiere matplotlib y haber corrido benchmark/medir_navegador.py."""
import json
import os
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(AQUI, "..", "benchmark", "resultados_navegador.json")))
TINTA, TINTA2, REJ = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "Helvetica", "font.size": 11, "axes.edgecolor": REJ, "xtick.color": TINTA2,
                     "ytick.color": TINTA2, "axes.labelcolor": TINTA2})

# ---------------------------------------------------------------- 1) tokens por página
series = [("captura de la página entera", "captura_pagina_entera", "#257de0"),
          ("captura de 1 pantalla (1280×900)", "captura_pantalla", "#f47230"),
          ("sentidos: texto + índice numerado", "texto_e_indice", "#00b894"),
          ("sentidos: solo índice de controles", "solo_indice", "#f2a600")]
paginas = list(R.keys())
fig, ax = plt.subplots(figsize=(12, 5.6))
alto = 0.19
for i, (nombre, clave, color) in enumerate(series):
    ys = np.arange(len(paginas)) + (i - 1.5) * (alto + 0.02)
    vals = [R[p][clave] for p in paginas]
    ax.barh(ys, vals, height=alto, color=color, label=nombre)
    for y, v in zip(ys, vals):
        ax.text(v * 1.08, y, "{:,}".format(v).replace(",", " "), va="center", fontsize=9.5, color=TINTA)
ax.set_yticks(range(len(paginas)), paginas)
ax.invert_yaxis()
ax.set_xscale("log")
ax.set_xlim(500, 120000)
ax.set_xlabel("tokens de entrada para que la IA «vea» la página (escala log)")
ax.set_title("Navegador para IA: costo de ver una página", loc="left", color=TINTA, fontsize=13)
ax.legend(loc="lower right", frameon=False, fontsize=10)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", color=REJ)
ax.set_axisbelow(True)
fig.text(0.01, 0.01, "Texto recortado a 6 000 caracteres (varias pantallas de contenido) y con cada control accionable "
         "por número. Tokens de imagen ≈ ancho·alto/750. Páginas públicas guardadas en local; método: benchmark/medir_navegador.py",
         fontsize=8.5, color=TINTA2)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(os.path.join(AQUI, "navegador_tokens.png"), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------- 2) demo: lo que ve una persona vs lo que recibe la IA
sys.path.insert(0, os.path.join(AQUI, ".."))
os.environ.setdefault("SENTIDOS_PERFIL", os.path.join(AQUI, "..", "benchmark", ".perfil_bench"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from sentidos import _motor, navegador  # noqa: E402

pag = os.path.abspath(os.path.join(AQUI, "..", "benchmark", "web", "nasa_svs.html"))
r = navegador.abrir(pathlib.Path(pag).as_uri())
cap = navegador.captura()
_motor.cerrar()
izq = Image.open(cap["ruta"]).convert("RGB")
izq.thumbnail((900, 640))
W, H = 1800, 760
lam = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(lam)
F = lambda s, b=False: ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial%s.ttf" % (" Bold" if b else ""), s)  # noqa: E731
mono = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 15)
d.text((30, 22), "Lo que ve una persona  ·  captura = %d tokens" % r["tokens_si_fuera_captura"]["pantalla"], font=F(22, True), fill="#f47230")
lam.paste(izq, (30, 70))
d.rectangle([30, 70, 30 + izq.width, 70 + izq.height], outline="#cccccc")
x0 = 960
d.text((x0, 22), "Lo que recibe la IA  ·  texto + índice = %d tokens" % r["tokens_aprox"], font=F(22, True), fill="#00876a")
lineas = ["url: svs.gsfc.nasa.gov/13943 (copia local)", "titulo: " + r["titulo"], "", "controles:"]
lineas += r["controles"][:18] + ["  … %d más" % (len(r["controles"]) - 18 + r.get("controles_ocultos", 0)), "",
                                 "texto: " + r["texto"][:300].replace("\n", " · ")]
y = 70
for l in lineas:
    while len(l) > 88:
        d.text((x0, y), l[:88], font=mono, fill="#222222"); y += 21; l = "    " + l[88:]
    d.text((x0, y), l, font=mono, fill="#222222")
    y += 21
d.text((x0, H - 62), "La IA responde: web_escribir(n=7, \"Hubble\", enter=True)  →  recibe solo lo que cambió", font=F(19, True), fill="#257de0")
d.text((30, H - 30), "Misma página (copia local, sin su CSS). El índice da a cada enlace/botón/campo un número accionable; el texto es exacto (no OCR).",
       font=F(15), fill="#6b6b6b")
lam.save(os.path.join(AQUI, "navegador_demo.png"))
print("ok")
