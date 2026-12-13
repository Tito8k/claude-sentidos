"""¿Cuántos tokens cuesta que la IA «vea» una página? Captura (pantalla y página entera) vs texto+índice de sentidos.
Usa copias locales de páginas públicas (benchmark/web/*.html) para que sea reproducible y sin red.
   python benchmark/medir_navegador.py"""
import glob
import json
import os
import pathlib
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
os.environ.setdefault("SENTIDOS_PERFIL", os.path.join(AQUI, ".perfil_bench"))
from sentidos import _motor, navegador  # noqa: E402

NOMBRES = {"wikipedia": "Wikipedia (artículo)", "python_docs": "Docs de Python", "nasa_svs": "NASA SVS", "hn": "Hacker News"}
res = {}
for f in sorted(glob.glob(os.path.join(AQUI, "web", "*.html"))):
    k = os.path.splitext(os.path.basename(f))[0]
    r = navegador.abrir(pathlib.Path(f).resolve().as_uri())                                     # texto recortado a 6 000 caracteres
    r2 = navegador.leer(con_texto=False)                                   # solo índice de controles
    res[NOMBRES.get(k, k)] = {"texto_e_indice": r["tokens_aprox"], "solo_indice": r2["tokens_aprox"],
                             "captura_pantalla": r["tokens_si_fuera_captura"]["pantalla"],
                             "captura_pagina_entera": r["tokens_si_fuera_captura"]["pagina_entera"],
                             "controles": len(r["controles"]) + r.get("controles_ocultos", 0)}
    print(k, res[NOMBRES.get(k, k)], flush=True)
_motor.cerrar()
json.dump(res, open(os.path.join(AQUI, "resultados_navegador.json"), "w"), ensure_ascii=False, indent=1)
