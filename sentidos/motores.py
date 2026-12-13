"""Motores locales multiplataforma (macOS y Windows). Se elige el mejor disponible; todo corre en tu equipo.

  OCR   : Apple Vision (macOS)  ·  RapidOCR ONNX (macOS/Windows/Linux)
  Voz   : faster-whisper (todas, 100 % local, tiempos por palabra)  ·  Apple Speech (macOS)
  Audio : PyAV (viene con faster-whisper; no hace falta ffmpeg)  ·  ffmpeg si está
"""
import os
import platform
import sys

import numpy as np

ES_MAC = sys.platform == "darwin"
ES_WIN = sys.platform.startswith("win")

_whisper = {}
_rapid = None


# ------------------------------------------------------------------------------------------------ audio
def decodificar_audio(ruta: str, sr: int = 16000) -> np.ndarray:
    """Cualquier audio/vídeo → float32 mono a `sr` Hz, con PyAV (sin ffmpeg externo)."""
    import av
    cont = av.open(ruta)
    res = av.AudioResampler(format="flt", layout="mono", rate=sr)
    trozos = []
    for frame in cont.decode(audio=0):
        for f in res.resample(frame):
            trozos.append(f.to_ndarray().reshape(-1))
    for f in res.resample(None) or []:
        trozos.append(f.to_ndarray().reshape(-1))
    cont.close()
    return np.concatenate(trozos).astype(np.float32) if trozos else np.zeros(0, np.float32)


# ------------------------------------------------------------------------------------------------ OCR
def ocr(ruta: str, idiomas: str = "es-ES,en-US", motor: str = "auto") -> dict:
    if motor in ("auto", "apple") and ES_MAC:
        from . import nativo
        r = nativo.ejecutar_json("ocr", ruta, idiomas)
        if "error" not in r or motor == "apple":
            r["motor"] = "apple-vision"
            return r
    global _rapid
    from rapidocr_onnxruntime import RapidOCR
    _rapid = _rapid or RapidOCR()
    res, _ = _rapid(ruta)
    from PIL import Image
    w, h = Image.open(ruta).size
    lineas = []
    for caja, texto, conf in res or []:
        xs, ys = [p[0] for p in caja], [p[1] for p in caja]
        lineas.append({"texto": texto, "confianza": round(float(conf), 2),
                       "caja": [int(min(xs)), int(min(ys)), int(max(xs) - min(xs)), int(max(ys) - min(ys))]})
    return {"ancho": w, "alto": h, "lineas": lineas, "motor": "rapidocr"}


# ------------------------------------------------------------------------------------------------ voz
def transcribir(ruta: str, idioma: str = "es", modelo: str = "small", motor: str = "whisper") -> dict:
    """faster-whisper local (por defecto, multiplataforma) o Apple Speech (motor='apple', macOS)."""
    if motor == "apple" and ES_MAC:
        from . import nativo, oidos
        wav = ruta if ruta.lower().endswith(".wav") else oidos.a_wav(ruta)
        r = nativo.ejecutar_json("transcribir", wav, idioma if "-" in idioma else {"es": "es-ES", "en": "en-US"}.get(idioma, idioma), timeout=900)
        r["motor"] = "apple-speech"
        return r
    from faster_whisper import WhisperModel
    clave = modelo
    if clave not in _whisper:
        _whisper[clave] = WhisperModel(modelo, device="cpu", compute_type="int8",
                                       cpu_threads=max(1, (os.cpu_count() or 4) - 1))
    audio = decodificar_audio(ruta)
    segs, info = _whisper[clave].transcribe(audio, language=(idioma.split("-")[0] or None) if idioma != "auto" else None,
                                            word_timestamps=True, vad_filter=True, beam_size=5)
    texto, palabras, frases = [], [], []
    for s in segs:
        texto.append(s.text.strip())
        frases.append({"ini": round(s.start, 2), "fin": round(s.end, 2), "texto": s.text.strip()})
        for w in s.words or []:
            palabras.append({"t": round(w.start, 2), "dur": round(w.end - w.start, 2), "palabra": w.word.strip(),
                             "p": round(w.probability, 2)})
    return {"motor": "faster-whisper-" + modelo, "idioma": info.language, "en_dispositivo": True,
            "duracion_s": round(info.duration, 2), "texto": " ".join(texto), "frases": frases, "segmentos": palabras}


# ------------------------------------------------------------------------------------------------ pantalla
def ventanas_windows() -> list:
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    lista = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, _):
        if u.IsWindowVisible(hwnd):
            n = u.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(hwnd, buf, n + 1)
                r = wintypes.RECT()
                u.GetWindowRect(hwnd, ctypes.byref(r))
                if r.right - r.left > 50 and r.bottom - r.top > 50:
                    lista.append({"id": int(hwnd), "app": "", "titulo": buf.value, "x": r.left, "y": r.top,
                                  "ancho": r.right - r.left, "alto": r.bottom - r.top})
        return True
    u.EnumWindows(cb, 0)
    return lista


def capturar_mss(destino: str, region: tuple | None = None) -> str:
    import mss
    import mss.tools
    with mss.mss() as s:
        mon = {"left": region[0], "top": region[1], "width": region[2], "height": region[3]} if region else s.monitors[0]
        img = s.grab(mon)
        mss.tools.to_png(img.rgb, img.size, output=destino)
    return destino


def plataforma() -> dict:
    return {"sistema": platform.system(), "version": platform.version(), "python": platform.python_version()}
