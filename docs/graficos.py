"""Genera docs/benchmark.png a partir de benchmark/resultados.json (requiere matplotlib).
Dos paneles independientes (sin doble eje): aciertos por método y tokens por método."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(AQUI, "..", "benchmark", "resultados.json")))
AZUL, NARANJA, GRIS, TINTA, TINTA2, REJ = "#257de0", "#f47230", "#b8b8b8", "#1f1f1f", "#6b6b6b", "#e6e6e6"

plt.rcParams.update({"font.family": "Helvetica", "font.size": 11, "axes.edgecolor": REJ, "axes.labelcolor": TINTA2,
                     "xtick.color": TINTA2, "ytick.color": TINTA2})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1, 1.6]})

# panel 1: aciertos (24 respuestas por brazo = 12 preguntas × 2 jurados)
J = R["jurados"]
acA = sum(v["aciertos"] for k, v in J.items() if k.endswith("_A"))
acB = sum(v["aciertos"] for k, v in J.items() if k.endswith("_B"))
nA = sum(v["de"] for k, v in J.items() if k.endswith("_A"))
nB = sum(v["de"] for k, v in J.items() if k.endswith("_B"))
barras = a1.bar(["sentidos", "a ciegas\n(12 fotogramas)"], [100 * acA / nA, 100 * acB / nB], color=[AZUL, NARANJA], width=0.55)
for b, t in zip(barras, ["%d/%d" % (acA, nA), "%d/%d" % (acB, nB)]):
    a1.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, t, ha="center", color=TINTA, fontsize=12, fontweight="bold")
a1.set_ylim(0, 112)
a1.set_ylabel("respuestas correctas (%)")
p = R.get("mcnemar", {}).get("p_exacto")
a1.set_title("Comprensión del vídeo · 2 jurados" + ("\nMcNemar exacto p = %.1e" % p if p is not None else ""),
             color=TINTA, loc="left", fontsize=12)

# panel 2: tokens de entrada al LLM por método (barras horizontales, ordenadas)
C = R["costos"]
items = [("sentidos (JSON + hoja)", C["A_sentidos (JSON + hoja)"], AZUL),
         ("a ciegas · 12 fotogramas, sin audio", C["B_ciego 12 fotogramas 1280x720 (sin audio)"], NARANJA),
         ("vídeo nativo ~1 fps + audio (estilo Gemini)", C["Nativo estilo Gemini 1 fps·258 + audio 32/s"], GRIS),
         ("a ciegas · 1 fps, sin audio", C["B_ciego 1 fps 1280x720 (sin audio)"], GRIS)]
items.sort(key=lambda x: x[1])
ys = range(len(items))
a2.barh(list(ys), [v for _, v, _ in items], color=[c for _, _, c in items], height=0.55)
for y, (n, v, _) in zip(ys, items):
    a2.text(v * 1.15, y, "{:,}".format(v).replace(",", " "), va="center", color=TINTA, fontsize=11)
a2.set_yticks(list(ys), [n for n, _, _ in items])
a2.set_xscale("log")
a2.set_xlim(1000, max(v for _, v, _ in items) * 6)
a2.set_xlabel("tokens de entrada para un vídeo de 3:07 (escala log)")
a2.set_title("Costo para el LLM", color=TINTA, loc="left", fontsize=12)
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
    a.grid(axis="x" if a is a2 else "y", color=REJ, linewidth=0.8)
    a.set_axisbelow(True)
fig.text(0.01, 0.01, "Vídeo: NASA SVS 13943 (entrevista, 3:07). Tokens de imagen ≈ ancho·alto/750. Detalle y método: benchmark/README.md",
         color=TINTA2, fontsize=9)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(os.path.join(AQUI, "benchmark.png"), dpi=150)
print(os.path.join(AQUI, "benchmark.png"))
