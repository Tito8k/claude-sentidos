"""OÍDOS: grabar, medir y transcribir audio EN LOCAL (ffmpeg + numpy + Apple Speech). Claude recibe texto y números.

Un minuto de audio no se le puede «pasar» a Claude; aquí se convierte en: transcripción con tiempos, volumen por
segundo, silencios, picos/golpes, tono dominante y un espectrograma pequeño (opcional).
"""
import os
import subprocess
import wave

import numpy as np
from PIL import Image

from . import motores, nativo
from .ojos import _ruta, tokens_estimados


def dispositivos() -> str:
    """Lista los micrófonos que ve ffmpeg (avfoundation)."""
    fmt = "dshow" if motores.ES_WIN else "avfoundation"
    r = subprocess.run([nativo.ffmpeg(), "-hide_banner", "-f", fmt, "-list_devices", "true", "-i", "dummy" if motores.ES_WIN else ""],
                       capture_output=True, text=True)
    return "\n".join(l.split("] ", 1)[-1] for l in r.stderr.splitlines() if ("AVFoundation" in l or "dshow" in l or "(audio)" in l))


def a_wav(ruta: str, sr: int = 16000) -> str:
    """Cualquier audio/vídeo → WAV mono 16 kHz (lo que necesitan el análisis y la transcripción)."""
    out = _ruta("audio", "wav")
    try:
        nativo.ffmpeg()
    except RuntimeError:                                                     # sin ffmpeg: PyAV
        x = motores.decodificar_audio(ruta, sr)
        with wave.open(out, "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
        return out
    r = subprocess.run([nativo.ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-i", ruta, "-vn", "-ac", "1", "-ar", str(sr), out],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-500:])
    return out


def grabar(segundos: float = 10, microfono: str = "0") -> dict:
    """Graba del micrófono N (ver dispositivos()). macOS pedirá permiso de Micrófono la primera vez."""
    out = _ruta("grabacion", "wav")
    entrada = ["-f", "dshow", "-i", "audio=" + str(microfono)] if motores.ES_WIN else ["-f", "avfoundation", "-i", ":" + str(microfono)]
    r = subprocess.run([nativo.ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", *entrada,
                        "-t", str(segundos), "-ac", "1", "-ar", "16000", out], capture_output=True, text=True, timeout=segundos + 30)
    if r.returncode != 0 or not os.path.exists(out):
        return {"error": "no se pudo grabar (¿permiso de Micrófono para la terminal?): " + r.stderr[-300:]}
    return {"ruta": out, **analizar(out, espectrograma=False)}


def _leer(ruta: str):
    if not ruta.lower().endswith(".wav"):
        x = motores.decodificar_audio(ruta)                                 # PyAV: sin ffmpeg externo
        return x, 16000, ruta
    with wave.open(ruta) as w:
        sr, n, ch, ancho = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        x = np.frombuffer(w.readframes(n), dtype={1: np.int8, 2: np.int16, 4: np.int32}[ancho]).astype(np.float32)
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    x /= float(2 ** (8 * ancho - 1))
    return x, sr, ruta


def analizar(ruta: str, espectrograma: bool = True) -> dict:
    """Volumen (dBFS) por segundo, silencios, picos/golpes con su tiempo, tono dominante y espectrograma reducido."""
    x, sr, ruta = _leer(ruta)
    dur = len(x) / sr
    if dur == 0:
        return {"error": "audio vacío"}
    v = max(1, sr // 10)                                                    # ventanas de 100 ms
    n = len(x) // v
    rms = np.sqrt((x[: n * v].reshape(n, v) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    por_seg = [round(float(db[i:i + 10].mean()), 1) for i in range(0, n, 10)]
    piso = float(np.percentile(db, 10))
    silencio = db < max(-50.0, piso + 6)
    tramos, ini = [], None
    for i, s in enumerate(np.r_[silencio, False]):
        if s and ini is None:
            ini = i
        elif not s and ini is not None:
            if i - ini >= 5:
                tramos.append([round(ini / 10, 1), round(i / 10, 1)])
            ini = None
    flujo = np.diff(db, prepend=db[0])
    picos = [round(i / 10, 1) for i in np.nonzero((flujo > 12) & (db > piso + 20))[0]][:50]
    f = np.abs(np.fft.rfft(x[: min(len(x), sr * 30)] * np.hanning(min(len(x), sr * 30))))
    fr = np.fft.rfftfreq(min(len(x), sr * 30), 1 / sr)
    banda = (fr > 50) & (fr < 5000)
    res = {"duracion_s": round(dur, 2), "dbfs_medio": round(float(db.mean()), 1), "dbfs_max": round(float(db.max()), 1),
           "volumen_por_segundo": por_seg[:300], "silencios_s": tramos[:50], "golpes_s": picos,
           "frecuencia_dominante_hz": round(float(fr[banda][np.argmax(f[banda])]), 1) if banda.any() else None,
           "habla_probable_pct": round(100 * float(((db > piso + 15)).mean()), 1)}
    if espectrograma:
        nfft, hop = 512, max(1, len(x) // 600)
        cols = [np.abs(np.fft.rfft(x[i:i + nfft] * np.hanning(nfft)))[:200] for i in range(0, len(x) - nfft, hop)][:600]
        if cols:
            S = 20 * np.log10(np.array(cols).T + 1e-6)
            S = np.clip((S - S.max() + 70) / 70, 0, 1)[::-1]
            im = Image.fromarray((255 * S).astype(np.uint8)).resize((600, 200))
            out = _ruta("espectrograma")
            im.save(out)
            res["espectrograma"] = out
            res["espectrograma_tokens"] = tokens_estimados(600, 200)
    return res


def transcribir(ruta: str, idioma: str = "es", modelo: str = "small", motor: str = "whisper") -> dict:
    """Voz → texto con tiempos por palabra, 100 % local (faster-whisper; motor='apple' usa Apple Speech en macOS)."""
    return motores.transcribir(ruta, idioma, modelo, motor)
