"""Benchmark reproducible: transcripción (WER con IC 95 % por bootstrap), costo en tokens por método y notas de los
jurados contra las respuestas oro.   python benchmark/medir.py
"""
import glob
import json
import math
import os
import re
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from sentidos import motores  # noqa: E402

VIDEO = os.path.join(AQUI, "datos", "nelson_canned.webm")
SRT = os.path.join(AQUI, "datos", "nelson_canned.en_US.srt")
rng = np.random.default_rng(0)


def norm(t):
    t = t.lower().replace("’", "'").replace("[slate]", " ")
    t = t.replace("openning", "opening").replace("costomers", "customers").replace("fix-priced", "fixed-priced")  # erratas del SRT
    t = re.sub(r"[^a-z0-9' ]+", " ", t.replace("-", " "))
    return t.split()


def srt_cues(p):
    cues = []
    for bloque in open(p, encoding="utf-8-sig").read().strip().split("\n\n"):
        ls = bloque.strip().splitlines()
        if len(ls) >= 3 and "-->" in ls[1]:
            a, b = ls[1].split("-->")
            f = lambda s: sum(float(x) * m for x, m in zip(s.strip().replace(",", ".").split(":"), (3600, 60, 1)))  # noqa: E731
            cues.append((f(a), f(b), " ".join(ls[2:])))
    return cues


def edicion(r, h):
    """(sustituciones + borrados + inserciones) entre listas de palabras."""
    d = np.arange(len(h) + 1)
    for i in range(1, len(r) + 1):
        prev, d[0] = d.copy(), i
        for j in range(1, len(h) + 1):
            d[j] = min(prev[j] + 1, d[j - 1] + 1, prev[j - 1] + (r[i - 1] != h[j - 1]))
    return int(d[len(h)])


def wer_con_ic(cues, palabras, ventana=20.0, n_boot=2000):
    """WER total e IC 95 % remuestreando ventanas de tiempo (bootstrap por bloques)."""
    fin = max(c[1] for c in cues)
    bloques = []
    for t0 in np.arange(0, fin + ventana, ventana):
        ref = sum((norm(c[2]) for c in cues if t0 <= (c[0] + c[1]) / 2 < t0 + ventana), [])
        hip = sum((norm(p["palabra"]) for p in palabras if t0 <= p["t"] + p["dur"] / 2 < t0 + ventana), [])
        if ref or hip:
            bloques.append((edicion(ref, hip), len(ref)))
    E = np.array([b[0] for b in bloques], float)
    N = np.array([b[1] for b in bloques], float)
    total = E.sum() / max(1, N.sum())
    idx = rng.integers(0, len(bloques), (n_boot, len(bloques)))
    boot = E[idx].sum(1) / np.maximum(1, N[idx].sum(1))
    return round(100 * total, 2), [round(100 * float(np.percentile(boot, 2.5)), 2), round(100 * float(np.percentile(boot, 97.5)), 2)]


def tokens_texto(s):
    return int(math.ceil(len(s) / 3.8))      # aproximación conservadora para texto mixto JSON


def main():
    cues = srt_cues(SRT)
    res = {"video": "NASA SVS 13943 · Nelson_Canned (3:07, 1280×720)", "wer": {}, "costos": {}}
    # 1) transcripción con varios motores locales
    for modelo in ("tiny", "base", "small", "distil-large-v3"):
        t = time.time()
        try:
            r = motores.transcribir(VIDEO, "en", modelo)
        except Exception as e:  # noqa: BLE001
            res["wer"][modelo] = {"error": str(e)[:200]}
            continue
        w, ic = wer_con_ic(cues, r["segmentos"])
        res["wer"][modelo] = {"wer_pct": w, "ic95": ic, "segundos": round(time.time() - t, 1), "palabras": len(r["segmentos"])}
        print(modelo, res["wer"][modelo], flush=True)
    # 2) costo en tokens de cada forma de «ver» el vídeo
    sent = json.load(open(os.path.join(AQUI, "resultado_sentidos.json")))
    sin_hoja = {k: v for k, v in sent.items() if k not in ("hoja_fotogramas",)}
    t_json = tokens_texto(json.dumps(sin_hoja, ensure_ascii=False))
    t_hoja = sent.get("tokens_para_mirar_hoja") or 0
    w, h, dur = 1280, 720, sent["duracion_s"]
    tok_frame = math.ceil(w * h / 750)
    res["costos"] = {
        "A_sentidos (JSON + hoja)": t_json + t_hoja,
        "A_sentidos solo JSON": t_json,
        "B_ciego 12 fotogramas 1280x720 (sin audio)": 12 * tok_frame,
        "B_ciego 1 fps 1280x720 (sin audio)": int(dur) * tok_frame,
        "Nativo estilo Gemini 1 fps·258 + audio 32/s": int(dur * (258 + 32)),
    }
    # 3) notas de jurados
    oro = {q["id"]: q["oro"] for q in json.load(open(os.path.join(AQUI, "preguntas.json")))}
    notas = {}
    for f in sorted(glob.glob(os.path.join(AQUI, "respuestas_*.json"))):
        d = json.load(open(f))
        aciertos = []
        for r in d["respuestas"]:
            txt = r["respuesta"].lower()
            ok = all(re.search(p, txt) for p in oro[r["id"]])
            aciertos.append(int(bool(ok)))
        notas["%s_%s" % (d["jurado"], d["brazo"])] = {"aciertos": sum(aciertos), "de": len(aciertos), "vector": aciertos,
                                                      "suficiencia": d.get("suficiencia_material_1a10")}
    res["jurados"] = notas
    # McNemar exacto A vs B (pareado por pregunta, juntando jurados)
    A = sum((v["vector"] for k, v in notas.items() if k.endswith("_A")), [])
    B = sum((v["vector"] for k, v in notas.items() if k.endswith("_B")), [])
    if A and B and len(A) == len(B):
        b = sum(1 for x, y in zip(A, B) if x and not y)
        c = sum(1 for x, y in zip(A, B) if y and not x)
        n = b + c
        p = min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n) if n else 1.0
        res["mcnemar"] = {"A_si_B_no": b, "B_si_A_no": c, "p_exacto": round(p, 6)}
    json.dump(res, open(os.path.join(AQUI, "resultados.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
