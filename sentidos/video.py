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
