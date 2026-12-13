# Investigación: claude-sentidos vs. asistentes multimodales nativos (13-dic-2026)

Leyenda: [V] verificado en fuente consultada hoy; [M] de memoria/conocimiento previo, sin re-verificar hoy; [?] no verificado.

## 1. Componentes locales gratuitos (macOS + Windows)

### 1.1 Voz a texto
| Opción | pip | Tamaño | Velocidad | Precisión publicada | Notas |
|---|---|---|---|---|---|
| faster-whisper (CTranslate2) | `faster-whisper` | tiny 75 MB, base 145, small 484, large-v3 ~3 GB (fp16), distil-large-v3 ~1.5 GB [M] | CPU int8: small ~4-8x tiempo real en CPU moderna [M]; sin GPU Metal (CPU en Mac) | Whisper large-v3 WER prom. 7.44 en Open ASR Leaderboard [V]; distil-large-v3.5 7.21 [V] | Timestamps por palabra (`word_timestamps=True`), VAD silero integrado (`vad_filter=True`). Multiplataforma. |
| whisper.cpp / pywhispercpp | `pywhispercpp` | igual que Whisper (ggml, cuantizable) | Core ML/Metal en Apple Silicon: muy rápido (large-v3-turbo varias veces tiempo real) [M] | = Whisper | Mejor opción en Mac; en Windows CPU/Vulkan. |
| mlx-whisper | `mlx-whisper` | idem | Muy rápido en Apple Silicon [M]; solo Mac | = Whisper | Solo macOS. |
| Parakeet TDT 0.6B v2/v3 (NVIDIA) | `parakeet-mlx` (Mac), `onnx-asr` o `sherpa-onnx` (Win/Mac) | ~600 M params (~1.2 GB fp16, ~650 MB int8 ONNX) [M] | RTFx altísimo (la familia Parakeet CTC 1.1B: 2793 vs 68.6 de Whisper large-v3) [V] | WER prom. Open ASR: v2 6.05, v3 6.32 [V]; mejor que Whisper large-v3 (7.44) [V] | v2 solo inglés; v3 25 idiomas europeos. Da timestamps por token/palabra. Licencia CC-BY-4.0 [M]. Top actual: Canary-Qwen 2.5B 5.63 [V] pero pesado. |
| Moonshine (Useful Sensors) | `moonshine-voice` / `useful-moonshine-onnx` | tiny ~27 M params, base ~61 M [M]; el repo habla de ~190/400 MB en archivos [V, discrepancia] | tiny ~5x menos cómputo que Whisper tiny; 237 ms vs 5863 ms en Raspberry Pi 5 (benchmark del propio proyecto) [V] | WER prom. tiny 12.66 vs Whisper tiny.en 12.81 [V]; claramente peor que Whisper-small+ | Bueno para streaming/baja latencia, no para máxima exactitud. |
| distil-whisper | via faster-whisper / transformers | distil-large-v3.5 ~1.5 GB | ~6x más rápido que large-v3 [M] | 7.21 prom. [V] | Solo inglés. |

Referencia WER en LibriSpeech test-clean: Whisper large-v3 ~2.0 %, Parakeet TDT 0.6B v2 ~1.7 % [M]. En habla real de video (ruido, acento) esperar 5-10 %. El Open ASR Leaderboard mide audio corto (<30 s) en inglés [V].

Recomendación: macOS = `parakeet-mlx` (inglés, el más preciso/rápido) o `mlx-whisper large-v3-turbo`; Windows/multiplataforma = `faster-whisper` (small/medium int8 o distil-large-v3) o `onnx-asr` con Parakeet. Apple Speech (actual) es válido pero solo Mac y menos preciso con vocabulario técnico [M].

### 1.2 Diarización sin token
- pyannote 3.1 requiere token HF y aceptar términos de uso [M] → evitar por defecto.
- Alternativas sin token: `sherpa-onnx` (modelos de diarización y embeddings 3D-Speaker/pyannote-segmentation exportados a ONNX, descargables sin login) [M]; `speechbrain` ECAPA-TDNN (`spkrec-ecapa-voxceleb`, ~80 MB, sin token) + clustering aglomerativo; `resemblyzer` (embeddings d-vector, 17 MB, `pip install resemblyzer`); `diart`/`pyannote` requieren token. `NeMo` Sortformer es pesado.
- Para "una persona hablando" bastará VAD + 1 embedding por segmento + clustering con umbral (detecta si hay un segundo hablante). DER publicado [?] (no consultado hoy).

### 1.3 VAD
- `silero-vad` (`pip install silero-vad`, modelo ONNX ~2 MB; ~1 ms por chunk de 30 ms en CPU) [M]. Licencia MIT. Ya está dentro de faster-whisper. Alternativa: `webrtcvad` (menos preciso). 

### 1.4 OCR
- `rapidocr-onnxruntime` / `rapidocr` (modelos PaddleOCR PP-OCR en ONNX, ~15 MB det+rec+cls, CPU) [M]; multilingüe, multiplataforma, sin PaddlePaddle. Precisión en texto de pantalla buena; algo inferior a Apple Vision en texto muy pequeño [?].
- Windows: `winsdk` / `winrt-Windows.Media.Ocr` (OCR nativo del sistema, sin descargas, idiomas instalados) [M].
- Mac: Apple Vision vía `pyobjc-framework-Vision` (ya usado).
- Alternativas: `easyocr` (pesa torch), `tesseract` (peor en pantalla).

### 1.5 Captura de pantalla
- `mss` (`pip install mss`): multiplataforma, rápido (decenas de fps), Windows/macOS/Linux [M]. En macOS exige permiso de Grabación de pantalla.

### 1.6 Cara / pose / gestos / emociones (video de persona hablando)
- `mediapipe` (`pip install mediapipe`): Face Landmarker (478 puntos + 52 blendshapes ARKit-like: jawOpen, mouthSmile, browDownLeft, eyeBlink…), Pose Landmarker (33 puntos), Hand Landmarker, Gesture Recognizer; modelos `.task` de ~3-10 MB; CPU en tiempo real [M]. Los blendshapes dan: apertura de boca (sincronía labial, hablante activo), parpadeo, sonrisa, cejas → señal barata de expresión sin enviar píxeles.
- Emoción: no hay clasificador local de referencia fiable; usar blendshapes → reglas (sonrisa, ceño) y prosodia. `fer`/`deepface` son pesados y poco fiables en video real [?]. Marcar como "indicio", no verdad.
- Lip-sync / quién habla: correlación entre `jawOpen` y energía de audio (VAD) — heurística propia, sin dependencias extra.
- Postura/gestos: pose de hombros/manos → "gesticula", "mira a cámara" (yaw/pitch de la matriz de transformación facial).

### 1.7 Prosodia
- `praat-parselmouth` (`pip install praat-parselmouth`): F0, intensidad, jitter/shimmer, formantes; método Praat estándar, muy preciso [M].
- `librosa` (`pyin` para F0, RMS, tempo de habla vía onsets); `pyworld`/`torchcrepe` alternativas. Salida compacta: F0 medio/rango, WPM, pausas (desde VAD), energía por ventana de 1 s.

### 1.8 Comprensión de video eficiente en tokens
- Selección de fotogramas: cortes de escena (`scenedetect`/`PySceneDetect`, o diferencias de histograma ya implementadas), luego 1 fotograma por escena + los de máximo cambio; dedup por similitud (pHash/SSIM). Para video hablado, la diapositiva/pantalla cambia poco: pocos fotogramas bastan. Literatura general: muestreo adaptativo supera al uniforme a igual presupuesto de tokens [M; sin cita puntual verificada hoy].
- Hojas de contacto (mosaicos): un solo imagen de N miniaturas reduce coste fijo por imagen; pérdida de detalle de texto → combinar con OCR.
- Captioning local pequeño: Florence-2-base (230 M params, ~0.5 GB, `transformers`, `trust_remote_code`), Florence-2-large (770 M); Moondream 2 (~1.9 B; `moondream` pip); SmolVLM-256M/500M (HuggingFace, ONNX/MLX disponibles) [M]. Latencia típica 0.5–3 s por imagen en Apple Silicon [?]. Útiles para describir escena/ropa/entorno; no para razonar.
- Presupuesto de tokens de referencia: Gemini 1 fps → ~100 tokens/s (baja res.) o ~300 tokens/s (alta res.) incl. audio [V]. Un JSON de sentidos para 3 min (transcripción ~450 palabras ≈ 700 tokens + cortes + prosodia + 5-10 captions) ≈ 1.5–3 k tokens, frente a 18–55 k de Gemini a 3 min.

## 2. Lo que publican OpenAI y Gemini (fecha de hoy 2026-12-13)

### GPT-6.3 Astra (OpenAI, lanzado 11-dic-2026 [V por prensa])
- Precio texto: $8.00 / 1M entrada, $0.40 / 1M entrada en caché, $40 / 1M salida; contexto 1.05 M, entrada máx. 922 k, salida 128 k [V, página oficial del modelo].
- Audio: entrada de audio soportada directamente en Responses API [V]; "tokeniza el sonido directamente" sin pasar por STT [V, VentureBeat]. Precio por minuto de audio o tokens por segundo: NO publicado en las páginas consultadas [?]. Los terceros que dicen que se factura a tarifa de texto no lo confirman.
- Video: la página oficial no lista video como modalidad de entrada; apunta a una herramienta de comprensión de video (`video_read`) [V]. VentureBeat dice que codifica varios fotogramas juntos y puede "hacer zoom" a segundos críticos con mayor frame rate [V]; no da fps ni tokens/fotograma [?].
- Benchmarks: LVBench (video de hora) 90.6 % a ~$0.26 por respuesta (GPT-6.2: 89.5 % a $5.11) [V, solo VentureBeat, no verificado en fuente OpenAI]. Video-MME: no encontrado [?].
- Recargo contexto largo >272 k: sugerido, no confirmado [?].

### Gemini
- Muestreo por defecto 1 fps, configurable `fps` 0–24; modo estático: 66 tokens/fotograma (res. baja) o 258 (alta); audio 32 tokens/s (1 Kbps mono); total ≈100 tokens/s (baja) o ≈300 tokens/s (alta); 1M de contexto = 3 h a baja o 1 h a alta [V, doc oficial de comprensión de video].
- Precios por 1M tokens (Paid, página oficial) [V]: Gemini 3.8 Flash $0.75 entrada / $3.75 salida hasta 31-dic-2026, luego $1.50 / $7.50; 3.1 Pro $2 / $12 (≤200 k); 3.1 Flash-Lite $0.25 texto/imagen/video y $0.50 audio; 3 Flash Preview $0.50 y audio $1.00; Live (audio a audio) $3/M entrada ≈ $0.005/min. (Aviso: nombres de modelo tal como los muestra la página; no hay forma de comprobarlos fuera de ella.)
- Coste ilustrativo (aritmética propia): 3 min a ~300 tok/s = 54 k tokens ≈ $0.04 con 3.8 Flash (promo) / $0.08 (tarifa desde enero); a ~100 tok/s ≈ $0.014. Es decir, el video nativo de Gemini ya es barato; la ventaja de "sentidos" no es precio por token sino reducir tokens del modelo caro (Opus) y dar transcripción/OCR/medidas exactas.
- Benchmarks Video-MME de Gemini 2026: no verificados hoy [?]. Para la comparación justa conviene medir nosotros.

Conclusión honesta: en coste bruto de entrada, Gemini Flash es muy competitivo. El caso de "sentidos" se gana en (a) exactitud de datos duros (palabras, texto en pantalla, tiempos, números), (b) determinismo/trazabilidad, (c) privacidad/local, y (d) uso con un LLM de razonamiento caro que no tiene entrada de audio/video.

## 3. Videos libres con transcripción oficial
Descargado el mejor candidato en `/Users/alberto/claude-sentidos/benchmark/datos/`:
- `nelson_canned.webm` (24 MB, 3:07) — Bill Nelson, Administrador de NASA, entrevista a cámara (una sola persona hablando). NASA SVS #13943. Licencia: obra de NASA/gobierno EE.UU. (dominio público por origen; la página SVS no declara licencia explícita).
- `nelson_canned.en_US.srt` y `.vtt` — subtítulos oficiales NASA. Limitación: 47 cues de ~4 s, marcas "[slate]" al inicio y erratas en el original ("openning", "costomers"); es subtítulo, no transcripción literal → normalizar al calcular WER y reportar el piso de error de la referencia.
- URLs (todas HTTP 200 con curl -I): https://svs.gsfc.nasa.gov/vis/a010000/a013900/a013943/Nelson_Canned.webm | .mp4 (242 MB) | Nelson_Canned.en_US.srt | Nelson_Canned.en_US.vtt
- Alternativas verificadas (200), no descargadas: Butch Wilmore OFT-2 (11.5 MB) `http://svs.gsfc.nasa.gov/vis/a010000/a013800/a013883/13883_Butch_Wilmore_OFT2_Interview.webm` + `Butch_Wilmore_OFT2_Interview_transcript.en_US.srt`; Nelson OFT-2 `.../a013883/Nelson_canned_OFT2.webm` + `Nelson_canned_OFT2.en_US.srt`; Raja Chari (6:48, sin SRT).
- Commons: varios clips NASA "Astronaut Moments" son dominio público, pero no se confirmó pista de subtítulos oficial [?]. Detalles en `datos/fuentes.md`.

Recomendación: para ampliar el set, usar Wilmore y Nelson-OFT2 (otros hablantes/acústica) y escribir a mano 8-10 preguntas por video.

## 4. Mejoras recomendadas (ordenadas por ganancia de exactitud / coste)
1. **STT mejor y con timestamps de palabra**: Parakeet TDT 0.6B v2 (`parakeet-mlx`/`onnx-asr`) o faster-whisper distil-large-v3 con VAD → WER ≈ 6-7 % promedio vs peor en Apple Speech; coste local cero. Mayor impacto en preguntas de contenido.
2. **Salida estructurada "transcripción + línea de tiempo"**: segmentos por silero-vad con timestamp, WPM, pausas y F0/energía (parselmouth) en pocas líneas; casi cero tokens extra, responde preguntas de tono/énfasis que el "ciego" no puede.
3. **Fotogramas solo cuando aportan**: cortes de escena + máximo 4-8 fotogramas reducidos (p. ej. 512 px) + OCR de cada uno; texto en pantalla (rótulos, nombres) vía OCR en vez de píxeles → ahorro >90 % de tokens de imagen.
4. **Señales de cara/gesto con MediaPipe** (blendshapes, mirada, pose) resumidas por ventana de 5 s ("sonríe 40 %, mira a cámara 90 %, gesticula con manos"): barato y cubre lo que la transcripción no ve.
5. **Captions locales con Florence-2-base/SmolVLM** de 1 fotograma por escena para escenario/vestuario/objetos, y diarización ligera (silero + ECAPA/resemblyzer + clustering) para detectar un segundo hablante. Añadir caché por hash de archivo para no repetir trabajo.
Extra: modo "zoom a demanda" (el LLM pide fotograma/ventana a más resolución, imitando lo que hace Astra) y salida con presupuesto de tokens configurable.

## 5. Protocolo de benchmark justo: "sentidos" vs "ciego"
- **Conjunto**: 3-5 videos libres con subtítulos oficiales (Nelson, Wilmore, Nelson-OFT2, + 1-2 más con ruido/otra voz). 10 preguntas por video escritas ANTES de ver resultados: 4 de contenido hablado, 2 de texto/visual en pantalla, 2 de tono/emoción/gestos, 2 numéricas/temporales ("¿en qué minuto menciona X?"). Respuestas de oro con timestamp, revisadas por humano.
- **Brazos**: (A) sentidos: JSON de herramientas (sin imágenes, o ≤N fotogramas si el algoritmo los elige); (B) ciego: N fotogramas uniformes a tamaño completo, sin audio (N = 8, 16, 32 para curva presupuesto/exactitud); (C) opcional: Gemini/Astra nativos con el video completo y fps por defecto; (D) oráculo: transcripción oficial + mismos fotogramas (techo).
- **Mismo LLM y mismo prompt** en A y B, temperatura 0, 3 repeticiones; fijar semilla de muestreo.
- **Métricas**: (1) WER de la transcripción (solo A, C): normalizar (minúsculas, sin puntuación, quitar "[slate]", números a palabras) y calcular con `jiwer`; reportar también CER y WER contra una segunda referencia (Whisper large-v3 corregido a mano) porque el SRT de NASA tiene erratas y es subtítulo. (2) Exactitud de preguntas: acierto exacto + juez LLM ciego al brazo con rúbrica 0/1, intervalo de confianza por bootstrap. (3) Tokens de entrada/salida totales y coste en $ con las tarifas de la sección 2 (documentar fecha); también coste de cómputo local (segundos). (4) Latencia de pared (extracción + LLM). (5) Exactitud por dólar = aciertos / $ y aciertos por 1 k tokens.
- **Controles**: contar tokens reales de la API (no estimados); registrar versión de modelos locales; no dejar que el brazo B vea el nombre del archivo ni metadatos; mismo orden aleatorizado de preguntas.
- **Reportar** honestamente limitaciones: n pequeño, un solo idioma, hablante en estudio (fácil), referencia imperfecta, tarifas de promoción de Gemini que cambian el 1-ene-2027, y que los números de Astra/Gemini de video son los publicados por proveedores/prensa, no reproducidos.

## Fuentes consultadas
- Open ASR Leaderboard (arXiv 2510.06961; blog HF https://huggingface.co/blog/open-asr-leaderboard; https://github.com/huggingface/open_asr_leaderboard)
- Moonshine: https://github.com/usefulsensors/moonshine, arXiv 2410.15608, 2509.02523, 2602.12241
- OpenAI: https://developers.openai.com/api/docs/models/gpt-6.3-astra ; VentureBeat (lanzamiento GPT-6.3 Astra)
- Gemini: https://aistudio.google.com/docs/video-understanding ; https://aistudio.google.com/docs/pricing (antes ai.google.dev/gemini-api/docs/*)
- NASA SVS: https://svs.gsfc.nasa.gov/13943 , https://svs.gsfc.nasa.gov/13883
