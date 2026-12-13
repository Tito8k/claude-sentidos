"""Prueba de humo de todas las herramientas (genera sus propios datos). Uso: python pruebas/prueba_rapida.py"""
import json
import os
import subprocess
import sys
import tempfile
import time
import wave

import numpy as np
from PIL import Image, ImageDraw

from sentidos import nativo, oidos, ojos, video

tmp = tempfile.mkdtemp()
ok = {}


def paso(nombre, f):
    t = time.time()
    try:
        r = f()
        if isinstance(r, dict) and "error" in r:
            raise RuntimeError(r["error"])
        ok[nombre] = "OK %.1fs" % (time.time() - t)
        return r
    except Exception as e:  # noqa: BLE001
        ok[nombre] = "FALLO: %s" % e
        return None


# imágenes de prueba con texto
a = os.path.join(tmp, "a.png")
b = os.path.join(tmp, "b.png")
im = Image.new("RGB", (800, 500), "white")
d = ImageDraw.Draw(im)
d.rectangle([100, 100, 300, 300], fill=(30, 90, 200))
d.text((420, 200), "Hola Claude 123", fill="black")
im.save(a)
d.ellipse([500, 300, 650, 450], fill=(220, 40, 40))
im.save(b)

r = paso("describir", lambda: ojos.describir(a))
r2 = paso("diferencias", lambda: ojos.diferencias(a, b))
assert r2 and r2["zonas"], r2
x = r2["zonas"][0]
assert 480 <= x["x"] <= 520 and 280 <= x["y"] <= 320, x          # encontró el círculo nuevo donde está
paso("similitud", lambda: ojos.similitud(a, b))
paso("hoja_contacto", lambda: ojos.hoja_contacto([a, b, a, b]))
paso("recortar", lambda: ojos.recortar(a, 100, 100, 200, 200))
paso("rejilla", lambda: ojos.rejilla(a))
if os.environ.get("CI") is None:                                         # en CI no hay escritorio
    paso("ventanas", lambda: ojos.ventanas())

# audio: 1 s de tono 440 Hz, 1 s de silencio, un golpe
sr = 16000
t = np.arange(sr) / sr
x = np.r_[0.5 * np.sin(2 * np.pi * 440 * t), np.zeros(sr), np.r_[np.ones(200) * 0.9, np.zeros(sr - 200)]]
wav = os.path.join(tmp, "t.wav")
with wave.open(wav, "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((x * 32767).astype(np.int16).tobytes())
au = paso("analizar_audio", lambda: oidos.analizar(wav))
assert au and abs(au["frecuencia_dominante_hz"] - 440) < 5, au
assert au["silencios_s"], au

# voz generada con el TTS del sistema (say en macOS, System.Speech en Windows) → transcripción local
aiff = os.path.join(tmp, "voz.aiff" if sys.platform == "darwin" else "voz.wav")
frase = "Hola, esta es una prueba de los oídos de Claude"
if sys.platform == "darwin":
    subprocess.run(["say", "-v", "Paulina", "-o", aiff, frase], check=False)
elif sys.platform.startswith("win"):
    ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          "$s.SetOutputToWaveFile('%s'); $s.Speak('%s'); $s.Dispose()" % (aiff, frase))
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=False)
if os.path.exists(aiff):
    tr = paso("transcribir", lambda: oidos.transcribir(aiff, "es", "base"))
    paso("ocr_rapidocr", lambda: ojos.leer_texto(a, motor="rapidocr"))
    print("transcripción:", json.dumps(tr, ensure_ascii=False)[:200])

# vídeo: 3 s, un cuadrado que se mueve y un corte de escena
vid = os.path.join(tmp, "v.mp4")
import cv2
vw = cv2.VideoWriter(vid, cv2.VideoWriter_fourcc(*"mp4v"), 20, (320, 240))
for k in range(60):
    f = np.full((240, 320, 3), 255 if k < 40 else 40, np.uint8)
    cv2.rectangle(f, (10 + k * 4, 100), (50 + k * 4, 140), (0, 0, 255), -1)
    vw.write(f)
vw.release()
vi = paso("analizar_video", lambda: video.analizar(vid, 6))
assert vi and vi["cortes_de_escena_s"], vi
paso("fotograma", lambda: video.fotograma(vid, 1.0))

print(json.dumps(ok, ensure_ascii=False, indent=1))
sys.exit(0 if all(v.startswith("OK") for v in ok.values()) else 1)
