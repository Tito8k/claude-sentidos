"""Descarga el vídeo y los subtítulos oficiales del benchmark (NASA SVS #13943, dominio público por origen NASA)."""
import os
import urllib.request

AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
BASE = "https://svs.gsfc.nasa.gov/vis/a010000/a013900/a013943/"
os.makedirs(AQUI, exist_ok=True)
for remoto, local in (("Nelson_Canned.webm", "nelson_canned.webm"), ("Nelson_Canned.en_US.srt", "nelson_canned.en_US.srt")):
    destino = os.path.join(AQUI, local)
    if not os.path.exists(destino):
        print("descargando", remoto)
        urllib.request.urlretrieve(BASE + remoto, destino)
print("listo:", AQUI)


# páginas públicas para benchmark/medir_navegador.py (no se redistribuyen: se descargan aquí)
WEB = os.path.join(os.path.dirname(AQUI), "web")
os.makedirs(WEB, exist_ok=True)
PAGINAS = {"wikipedia": "https://en.wikipedia.org/wiki/Cape_Hatteras_Light",
           "python_docs": "https://docs.python.org/3/library/asyncio-task.html",
           "nasa_svs": "https://svs.gsfc.nasa.gov/13943",
           "hn": "https://news.ycombinator.com/"}
for nombre, url in PAGINAS.items():
    destino = os.path.join(WEB, nombre + ".html")
    if not os.path.exists(destino):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 claude-sentidos-benchmark"})
        open(destino, "wb").write(urllib.request.urlopen(req, timeout=30).read())
        print("página", nombre)
print("listo:", WEB)
