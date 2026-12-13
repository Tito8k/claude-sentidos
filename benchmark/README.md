# Benchmark: `sentidos` vs análisis a ciegas

![benchmark](../docs/benchmark.png)

**Vídeo:** entrevista a Bill Nelson, administrador de NASA (NASA SVS #13943, 3:07, 1280×720, dominio público por
origen NASA; ver `datos/fuentes.md`). **Referencia:** subtítulos oficiales `.srt` de NASA.
`python benchmark/descargar_datos.py` baja el vídeo y los subtítulos; `python benchmark/medir.py` repite todo.

## Brazos

| Brazo | Qué recibe el modelo |
|---|---|
| **A · sentidos** | el JSON de `entender_video` (transcripción con tiempos, ritmo, pausas, énfasis, cara, OCR de rótulos) + 1 hoja con 8 fotogramas clave |
| **B · a ciegas** | 12 fotogramas uniformes a tamaño completo, sin audio (lo que hace un LLM sin herramientas) |

## Jurados

Dos jurados (agentes Claude Sonnet independientes) responden 12 preguntas (10 de contenido hablado, 2 visuales) **solo
con el material de su brazo**. Diseño cruzado: en la ronda 2 se lanzan agentes nuevos con el brazo contrario, para que
nadie se contamine con lo visto. Las respuestas se puntúan automáticamente contra las palabras clave «oro»
(`preguntas.json`), sin intervención humana.

## Resultados

| | A · sentidos | B · a ciegas |
|---|---|---|
| Respuestas correctas (2 jurados × 12) | **24 / 24 (100 %)** | 4 / 24 (17 %) |
| Suficiencia del material (1–10, según el jurado) | 9 y 9 | 3 y 2 |
| Tokens de entrada estimados del material | **2 640** | 14 748 |
| Tokens reales gastados por cada agente jurado* | **36 934 / 37 002** | 47 549 / 47 586 |

\*Total del agente, incluida su carga fija (instrucciones y herramientas), con la misma tarea y el mismo modelo: la
diferencia (~10 600 tokens) es el costo extra de mirar fotogramas.

- **McNemar exacto** (pareado por pregunta y jurado): 20 discordancias, las 20 a favor de A → **p = 1,9 × 10⁻⁶**.
- El brazo B no puede responder nada de lo hablado; incluso falla el rótulo inicial porque el muestreo uniforme
  empieza en el segundo 7,8. `sentidos` elige fotogramas por cambio de escena y lee el rótulo con OCR.

### Transcripción local (WER contra el SRT oficial, IC 95 % por bootstrap de bloques de 20 s)

| Modelo Whisper (CPU, int8) | WER | IC 95 % | Tiempo para 3:07 |
|---|---|---|---|
| tiny | 5,1 % | 2,8–7,4 | 14 s |
| base | 6,8 % | 4,5–8,7 | 12 s |
| **small** (por defecto) | **5,1 %** | 2,4–7,9 | 28 s |
| distil-large-v3 | 5,7 % | 3,6–8,5 | 62 s |

Los intervalos se superponen: con este audio limpio, hasta `tiny` basta. El suelo de ~5 % lo pone en parte la propia
referencia (subtítulos de emisión, no transcripción literal; se normalizaron sus erratas).

## Comparación con modelos con vídeo/audio nativo

| Forma de dárselo al modelo | Tokens de entrada (3:07) | Costo a $8 / M tokens de entrada** |
|---|---|---|
| **sentidos** (JSON + hoja) | **2 640** | **$0,021** |
| sentidos, solo JSON (sin mirar imagen) | 1 579 | $0,013 |
| vídeo nativo estilo Gemini (1 fps × 258 + 32/s de audio, doc. oficial de Google) | 54 389 | $0,435 |
| 12 fotogramas a tamaño completo (sin audio) | 14 748 | $0,118 |
| 1 fotograma por segundo a tamaño completo (sin audio) | 229 823 | $1,839 |

\*\*$8 / M es el precio de entrada publicado de GPT-6.3 Astra (ver `investigacion.md`); úsalo solo como referencia común.
OpenAI no publica cuántos tokens cuesta un minuto de vídeo o audio en Astra, así que **no** afirmamos su cifra exacta.
Lo que sí se puede decir: con `sentidos`, cualquier modelo de texto (Claude Opus 5.5 incluido) recibe el contenido
completo de un vídeo hablado por **~20× menos tokens** que la ingesta nativa a 1 fps, y con datos trazables
(tiempos por palabra, OCR con caja, pausas) que la ingesta nativa no devuelve.

## Límites (honestos)

- n pequeño: un vídeo, en inglés, de una sola persona, con buen audio. Faltan pruebas con ruido, varios hablantes,
  español y vídeos con mucha acción visual (donde los fotogramas pesan más que el audio).
- Las preguntas favorecen el contenido hablado (10 de 12), que es justamente lo que el brazo B no puede oír: el
  resultado mide «entender a una persona hablando», no comprensión visual general.
- El detector de caras clásico (Haar) dio falsos positivos («personas_max: 3» con una sola persona); la presencia y el
  plano sí fueron correctos. Mejora prevista: MediaPipe/YuNet.
- No se probó contra GPT-6.3 Astra ni Gemini reales (requiere sus cuentas); la comparación de costo usa sus tarifas
  publicadas.
