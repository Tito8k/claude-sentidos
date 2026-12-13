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
