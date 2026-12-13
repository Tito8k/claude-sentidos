"""VÍDEO: movimiento y cambios de escena en local. Claude recibe una hoja con los fotogramas clave + una curva de
movimiento en números, en vez de cientos de fotogramas.
"""
import os

import cv2
import numpy as np
from PIL import Image

from .ojos import _ruta, hoja_contacto


def _abrir(ruta):
    cap = cv2.VideoCapture(ruta)
    if not cap.isOpened():
        raise RuntimeError("no se pudo abrir " + ruta)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    return cap, fps, n


def analizar(ruta: str, max_clave: int = 12, muestras_por_s: float = 4) -> dict:
    """Movimiento por segundo (0–100), cortes de escena, fotogramas clave en una hoja de contacto y mapa de calor
    de dónde hubo movimiento."""
    cap, fps, n = _abrir(ruta)
    paso = max(1, int(fps / muestras_por_s))
    prev, hist_prev = None, None
    mov, cortes, cand = [], [], []
    calor = None
    i = 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if i % paso == 0:
            ok, f = cap.retrieve()
            if not ok:
                break
            g = cv2.cvtColor(cv2.resize(f, (320, int(320 * f.shape[0] / f.shape[1]))), cv2.COLOR_BGR2GRAY)
            g = cv2.GaussianBlur(g, (5, 5), 0)
            h = cv2.calcHist([g], [0], None, [32], [0, 256]).ravel()
            h /= h.sum() + 1e-9
            t = i / fps
            if prev is not None:
                d = cv2.absdiff(g, prev)
                m = float((d > 20).mean())
                mov.append((t, m))
                calor = d.astype(np.float32) if calor is None else calor + d
                corte = 0.5 * float(np.abs(h - hist_prev).sum())
                if corte > 0.5:
                    cortes.append(round(t, 2))
                cand.append((corte + m, t, f))
            else:
                cand.append((10.0, t, f))
            prev, hist_prev = g, h
        i += 1
    cap.release()
    dur = i / fps
    cand.sort(key=lambda c: -c[0])
    elegidos, tiempos = [], []
    for s, t, f in cand:
        if all(abs(t - u) > max(1.0, dur / (max_clave * 2)) for u in tiempos):
            elegidos.append((t, f))
            tiempos.append(t)
        if len(elegidos) >= max_clave:
            break
    elegidos.sort(key=lambda e: e[0])
    rutas = []
    for t, f in elegidos:
        p = _ruta("fotograma", "jpg")
        cv2.imwrite(p, f)
        rutas.append(p)
    hoja = hoja_contacto(rutas, columnas=4, titulos=["%.1f s" % t for t, _ in elegidos]) if rutas else {}
    por_s = {}
    for t, m in mov:
        por_s.setdefault(int(t), []).append(m)
    res = {"duracion_s": round(dur, 2), "fps": round(fps, 2), "cortes_de_escena_s": cortes[:100],
           "movimiento_por_segundo": [round(100 * float(np.mean(v)), 1) for _, v in sorted(por_s.items())][:600],
           "fotogramas_clave_s": [round(t, 2) for t, _ in elegidos], "hoja": hoja.get("ruta"),
           "tokens_hoja": hoja.get("tokens_hoja")}
    if calor is not None:
        c = cv2.applyColorMap(cv2.normalize(calor, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8), cv2.COLORMAP_JET)
        p = _ruta("calor_movimiento", "jpg")
        cv2.imwrite(p, c)
        res["mapa_movimiento"] = p
    return res


def fotograma(ruta: str, segundo: float) -> dict:
    """Un fotograma exacto (para mirar un instante concreto)."""
    cap, fps, n = _abrir(ruta)
    cap.set(cv2.CAP_PROP_POS_MSEC, segundo * 1000)
    ok, f = cap.read()
    cap.release()
    if not ok:
        return {"error": "no hay fotograma en %.2f s" % segundo}
    p = _ruta("fotograma", "jpg")
    cv2.imwrite(p, f)
    return {"ruta": p}


def _caras(frame_gris, _cache={}):
    if "c" not in _cache:
        _cache["c"] = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    return _cache["c"].detectMultiScale(frame_gris, 1.15, 5, minSize=(24, 24))


def entender(ruta: str, idioma: str = "es", modelo: str = "small", max_clave: int = 8, vocabulario: str = "") -> dict:
    """TODO-EN-UNO para un vídeo (p. ej. una persona hablando): transcripción con tiempos, ritmo del habla, pausas,
    énfasis (volumen), presencia/encuadre de la cara, movimiento, texto en pantalla (OCR de fotogramas clave) y una
    hoja de contacto. Devuelve un resumen compacto + el costo en tokens de mirarlo."""
    from . import motores, oidos
    t_ini = __import__("time").time()
    vis = analizar(ruta, max_clave=max_clave)
    # cara por muestreo (1 fps)
    cap, fps, n = _abrir(ruta)
    caras, i = [], 0
    paso = max(1, int(round(fps)))
    while True:
        if not cap.grab():
            break
        if i % paso == 0:
            ok, f = cap.retrieve()
            if not ok:
                break
            g = cv2.cvtColor(cv2.resize(f, (480, int(480 * f.shape[0] / f.shape[1]))), cv2.COLOR_BGR2GRAY)
            c = _caras(g)
            if len(c):
                x, y, w, h = max(c, key=lambda r: r[2] * r[3])
                caras.append((i / fps, len(c), (x + w / 2) / g.shape[1], (y + h / 2) / g.shape[0], w * h / (g.shape[0] * g.shape[1])))
            else:
                caras.append((i / fps, 0, None, None, 0.0))
        i += 1
    cap.release()
    con_cara = [c for c in caras if c[1] > 0]
    cara = {"presente_pct": round(100 * len(con_cara) / max(1, len(caras)), 1),
            "personas_max": int(max((c[1] for c in caras), default=0)),
            "posicion_media": [round(float(np.mean([c[2] for c in con_cara])), 2), round(float(np.mean([c[3] for c in con_cara])), 2)] if con_cara else None,
            "tamaño_medio_pct_cuadro": round(100 * float(np.mean([c[4] for c in con_cara])), 1) if con_cara else 0.0,
            "plano": None}
    if con_cara:
        tm = cara["tamaño_medio_pct_cuadro"]
        cara["plano"] = "primer plano" if tm > 12 else ("plano medio" if tm > 3 else "plano general")
    # audio + voz
    try:
        au = oidos.analizar(ruta, espectrograma=False)
    except Exception as e:  # noqa: BLE001
        au = {"error": str(e)}
    try:
        tr = motores.transcribir(ruta, idioma, modelo) if not vocabulario else _transcribir_vocab(ruta, idioma, modelo, vocabulario)
    except Exception as e:  # noqa: BLE001
        tr = {"error": str(e), "segmentos": [], "texto": ""}
    pal = tr.get("segmentos", [])
    habla_s = sum(p["dur"] for p in pal) or 1e-6
    pausas = []
    for a, b in zip(pal, pal[1:]):
        hueco = b["t"] - (a["t"] + a["dur"])
        if hueco >= 0.7:
            pausas.append([round(a["t"] + a["dur"], 1), round(hueco, 1)])
    dur = vis["duracion_s"] or au.get("duracion_s", 0)
    vol = au.get("volumen_por_segundo", [])
    enfasis = []
    if vol:
        umbral = np.percentile(vol, 90)
        enfasis = [s for s, v in enumerate(vol) if v >= umbral][:15]
    # OCR de fotogramas clave (rótulos, diapositivas)
    textos = []
    for t in vis.get("fotogramas_clave_s", [])[:max_clave]:
        fr = fotograma(ruta, t)
        if "ruta" in fr:
            o = motores.ocr(fr["ruta"])
            lineas = [l["texto"] for l in o.get("lineas", []) if l.get("confianza", 1) >= 0.6 and len(l["texto"]) > 2]
            if lineas:
                textos.append({"t": t, "texto": lineas[:8]})
    res = {
        "duracion_s": dur,
        "transcripcion": tr.get("texto", ""),
        "frases": tr.get("frases", []),
        "motor_voz": tr.get("motor"),
        "habla": {"palabras": len(pal), "palabras_por_minuto": round(60 * len(pal) / max(1e-6, dur), 1) if dur else None,
                  "pausas_largas": pausas[:30], "confianza_media": round(float(np.mean([p.get("p", 1) for p in pal])), 2) if pal else None,
                  "palabras_dudosas": [p["palabra"] for p in pal if p.get("p", 1) < 0.5][:20]},
        "audio": {k: au.get(k) for k in ("dbfs_medio", "dbfs_max", "silencios_s", "frecuencia_dominante_hz") if k in au},
        "enfasis_s": enfasis,
        "cara": cara,
        "movimiento_medio": round(float(np.mean(vis["movimiento_por_segundo"])), 1) if vis["movimiento_por_segundo"] else 0,
        "cortes_de_escena_s": vis["cortes_de_escena_s"],
        "texto_en_pantalla": textos,
        "hoja_fotogramas": vis.get("hoja"),
        "tokens_para_mirar_hoja": vis.get("tokens_hoja"),
        "segundos_de_proceso": round(__import__("time").time() - t_ini, 1),
    }
    return res


def _transcribir_vocab(ruta, idioma, modelo, vocabulario):
    from . import motores
    from faster_whisper import WhisperModel
    m = motores._whisper.get(modelo) or WhisperModel(modelo, device="cpu", compute_type="int8")
    motores._whisper[modelo] = m
    audio = motores.decodificar_audio(ruta)
    segs, info = m.transcribe(audio, language=idioma, word_timestamps=True, vad_filter=True, beam_size=5, initial_prompt=vocabulario)
    texto, pal, frases = [], [], []
    for s in segs:
        texto.append(s.text.strip())
        frases.append({"ini": round(s.start, 2), "fin": round(s.end, 2), "texto": s.text.strip()})
        for w in s.words or []:
            pal.append({"t": round(w.start, 2), "dur": round(w.end - w.start, 2), "palabra": w.word.strip(), "p": round(w.probability, 2)})
    return {"motor": "faster-whisper-" + modelo, "texto": " ".join(texto), "frases": frases, "segmentos": pal}
