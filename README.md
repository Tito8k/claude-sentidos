# claude-sentidos 👁️👂

**Ojos y oídos locales y económicos para Claude.** Un servidor MCP para macOS que hace el análisis pesado de imagen,
texto en pantalla, audio, voz y vídeo **en tu Mac** (OpenCV, Apple Vision, Apple Speech, ffmpeg) y le entrega a Claude
**números y resúmenes compactos** en lugar de montones de píxeles.

> *Eyes and ears for Claude, computed locally: screen capture, OCR, image diff/similarity, audio analysis,
> on-device speech-to-text and video motion/keyframes, exposed as MCP tools that return compact JSON.*

## Por qué es económico

Para Claude, una imagen cuesta ≈ `ancho × alto / 750` tokens (una captura 1600×900 ≈ 1 900 tokens). Y el audio y el
vídeo directamente no los puede recibir. `sentidos` invierte el flujo:

| En vez de… | sentidos devuelve… | Ahorro típico |
|---|---|---|
| mandar 12 capturas | **1 hoja de contacto** numerada | 5–10× |
| mirar si «algo cambió» | `diferencias` → % y cajas de las zonas | ~100× (solo JSON) |
| leer texto de una imagen | `leer_texto` (OCR de Apple Vision) | sin tokens de imagen |
| comparar render vs foto/plano | `similitud` → IoU, bordes, SSIM, puntaje 0–1 | solo JSON |
| un vídeo de 2 min | movimiento por segundo + cortes + hoja de 12 fotogramas clave | de imposible a ~1 imagen |
| un audio | transcripción con tiempos + volumen, silencios, golpes, tono | solo texto |

La regla del servidor: **primero números, luego píxeles reducidos, recortes o hojas; nunca capturas a tamaño completo.**

## Herramientas

| Ojos | Oídos | Vídeo |
|---|---|---|
| `ventanas`, `capturar` (pantalla, ventana o región) | `microfonos`, `grabar_audio` | `analizar_video` |
| `describir` (brillo, nitidez, colores, bordes, OCR) | `analizar_audio` (dBFS/s, silencios, golpes, tono, espectrograma) | `fotograma` |
| `leer_texto` (OCR Vision con cajas) | `transcribir` (Apple Speech, tiempos por palabra) | |
| `diferencias`, `similitud`, `hoja_contacto` | | |
| `recortar` (zoom de un detalle), `rejilla` (coordenadas), `ver` | | |

## Instalación (macOS 13+, Apple Silicon o Intel)

```bash
git clone https://github.com/<tu-usuario>/claude-sentidos && cd claude-sentidos
python3 -m venv .venv && .venv/bin/pip install -e .
# audio/vídeo: ffmpeg en el PATH (brew install ffmpeg) o SENTIDOS_FFMPEG=/ruta/a/ffmpeg
claude mcp add sentidos -- "$PWD/.venv/bin/sentidos"        # Claude Code
```

Las herramientas nativas (`ocr`, `transcribir`, `ventanas`) están en Swift: se compilan solas la primera vez
(necesitas las Command Line Tools de Xcode) y quedan en `~/.cache/claude-sentidos`.

**Permisos de macOS** (se piden la primera vez, para la app desde la que corres Claude: Terminal, iTerm, etc.):
Grabación de pantalla (capturar), Micrófono (grabar), Reconocimiento de voz (transcribir).

**Privacidad:** imagen, OCR, audio y vídeo se procesan en tu Mac. La transcripción usa el modelo de Apple **en el
dispositivo** si el idioma está descargado (Ajustes → Teclado → Dictado); si no, Apple Speech puede usar sus
servidores; el campo `en_dispositivo` de la respuesta lo indica.

## Prueba

```bash
SENTIDOS_FFMPEG=$(which ffmpeg) .venv/bin/python pruebas/prueba_rapida.py
```
Genera sus propios datos (imágenes, un tono de 440 Hz, voz con `say`, un vídeo con un corte) y verifica que cada
herramienta encuentra lo que debe (p. ej. la zona exacta que cambió, la frecuencia, el corte de escena).

## Licencia

MIT
