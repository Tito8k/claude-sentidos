# claude-sentidos 👁️👂

[![pruebas](https://github.com/Tito8k/claude-sentidos/actions/workflows/pruebas.yml/badge.svg)](https://github.com/Tito8k/claude-sentidos/actions/workflows/pruebas.yml)
[![claude-sentidos MCP server](https://glama.ai/mcp/servers/Tito8k/claude-sentidos/badges/score.svg)](https://glama.ai/mcp/servers/Tito8k/claude-sentidos)
![macOS](https://img.shields.io/badge/macOS-13%2B-lightgrey) ![Windows](https://img.shields.io/badge/Windows-10%2F11-blue) ![MIT](https://img.shields.io/badge/licencia-MIT-green)

**Ojos y oídos locales y económicos para Claude.** Un servidor MCP para **macOS y Windows** que hace el análisis pesado de
imagen, texto en pantalla, audio, voz y vídeo **en tu equipo** (OpenCV, Whisper, Apple Vision / RapidOCR) y le entrega a Claude
**números y resúmenes compactos** en lugar de montones de píxeles.

Incluye además un **navegador para IA** (lee las páginas como texto + índice numerado de controles, con sesiones
persistentes) y **búsqueda web en paralelo**.

> *Eyes and ears for Claude, computed locally: screen capture, OCR, image diff/similarity, audio analysis,
> on-device speech-to-text, video understanding, a token-efficient AI browser and parallel web search — as MCP tools
> that return compact JSON.*

![arquitectura](docs/arquitectura.png)

## Resultado (benchmark reproducible)

![benchmark](docs/benchmark.png)

Entrevista de NASA de 3:07: con `sentidos`, dos jurados independientes acertaron **24/24** preguntas usando
**2 640 tokens**; con 12 fotogramas a ciegas, **4/24** con 14 748 tokens (McNemar p = 1,9·10⁻⁶). Frente a la ingesta
nativa de vídeo a 1 fps (~54 000 tokens) es **~20× más barato** y devuelve datos trazables. Transcripción local con
WER ≈ 5 % contra los subtítulos oficiales. Método, cifras y límites: [`benchmark/README.md`](benchmark/README.md).

## Navegador para IA

![demo del navegador](docs/navegador_demo.png)

Un Chromium propio que la IA maneja **por número**: cada página llega como texto exacto + índice de enlaces, botones y
campos (`[7] a: show`), y la IA responde `web_clic(n)` o `web_escribir(3, "…", enter=True)`. Tras cada acción recibe
**solo lo que cambió**.

- **Sesiones persistentes:** `web_iniciar_sesion(url)` abre la ventana; tú inicias sesión **una vez** por sitio y queda
  guardada en el perfil del navegador de la IA (`~/.cache/claude-sentidos/perfil-navegador`). Después opera sola.
- **Seguro por diseño:** no lee cookies ni credenciales de tus otros navegadores, no escribe en campos de contraseña y
  `web_sesiones` lista dominios, nunca valores.
- **Búsqueda rápida:** `buscar_web([...])` lanza hasta 10 consultas a la vez y devuelve título, URL y fragmento.

![tokens del navegador](docs/navegador_tokens.png)

Honesto: leer una página como texto + índice (~2 000–2 700 tokens) cuesta **más que una captura de una sola pantalla**
(1 536), pero trae hasta 6 000 caracteres de texto exacto (varias pantallas) y cada control es accionable; frente a una
captura de la **página entera** es 1,2–14× más barato, y el índice solo (~800–1 000) cuesta menos que una captura.
Medido con `benchmark/medir_navegador.py`.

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

**Estrella:** `entender_video` → todo en una llamada: transcripción con tiempos, palabras/min, pausas, énfasis, cara
(presencia y plano), movimiento, cortes, texto en pantalla (OCR) y una hoja de fotogramas clave.

| Ojos | Oídos | Vídeo |
|---|---|---|
| `ventanas`, `capturar` (pantalla, ventana o región) | `microfonos`, `grabar_audio` | `analizar_video` |
| `describir` (brillo, nitidez, colores, bordes, OCR) | `analizar_audio` (dBFS/s, silencios, golpes, tono, espectrograma) | `fotograma` |
| `leer_texto` (OCR con cajas) | `transcribir` (Whisper local, tiempos por palabra) | `entender_video` |
| `diferencias`, `similitud`, `hoja_contacto` | | |
| `recortar` (zoom de un detalle), `rejilla` (coordenadas), `ver` | | |

| Navegador para IA | Búsqueda |
|---|---|
| `web_iniciar_sesion`, `web_abrir`, `web_leer` (`solo_cambios`), `web_clic`, `web_escribir`, `web_seleccionar`, `web_tecla`, `web_atras`, `web_buscar_en_pagina`, `web_captura`, `web_sesiones` | `buscar_web` |

## Instalación

**macOS 13+** (Apple Silicon o Intel):
```bash
git clone https://github.com/<tu-usuario>/claude-sentidos && cd claude-sentidos
./instalar.sh            # crea .venv, instala, prueba y registra «sentidos» en Claude Code
```

**Windows 10/11** (PowerShell, Python 3.11+):
```powershell
git clone https://github.com/<tu-usuario>/claude-sentidos; cd claude-sentidos
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

Manual en cualquier sistema: `python -m venv .venv`, `pip install -e .`, `claude mcp add sentidos -- <ruta>/.venv/bin/sentidos`
(en Windows `.venv\Scripts\sentidos.exe`).

| Función | macOS | Windows |
|---|---|---|
| Captura de pantalla / ventana | `screencapture` + lista de ventanas (Swift) | `mss` + `EnumWindows` |
| OCR | Apple Vision (o RapidOCR) | RapidOCR (ONNX) |
| Voz → texto | Whisper local (o Apple Speech con `motor="apple"`) | Whisper local |
| Decodificar audio/vídeo | PyAV (incluido) | PyAV (incluido) |
| Grabar micrófono | ffmpeg `avfoundation` | ffmpeg `dshow` |

Las herramientas Swift de macOS se compilan solas la primera vez (Command Line Tools de Xcode) en
`~/.cache/claude-sentidos`. El modelo Whisper se descarga una vez (~75–500 MB según tamaño) y luego todo es offline.

**Permisos de macOS** (para la app desde la que corres Claude): Grabación de pantalla, Micrófono, Reconocimiento de voz.

**Privacidad:** imagen, OCR, audio, voz (Whisper) y vídeo se procesan en tu equipo. Solo `motor="apple"` puede usar
los servidores de Apple si el idioma no está descargado (`en_dispositivo` lo indica).

## Prueba

```bash
.venv/bin/python pruebas/prueba_rapida.py          # 12 pruebas de ojos/oídos/vídeo, genera sus propios datos
.venv/bin/python pruebas/prueba_navegador.py       # 13 pruebas del navegador y la búsqueda, sin internet
python benchmark/descargar_datos.py && .venv/bin/python benchmark/medir.py   # benchmark completo
```
Genera sus propios datos (imágenes, un tono de 440 Hz, voz con `say`, un vídeo con un corte) y verifica que cada
herramienta encuentra lo que debe (p. ej. la zona exacta que cambió, la frecuencia, el corte de escena).

## En Glama

`claude-sentidos` está en el [registro de servidores MCP de Glama](https://glama.ai/mcp/servers/Tito8k/claude-sentidos),
donde puedes ver sus herramientas, su puntuación de calidad y probarlo en línea con el
[MCP Inspector](https://glama.ai/mcp/inspector) antes de instalarlo.

## Lo que falta / límites

- La búsqueda con buscadores reales (DuckDuckGo → Bing) está probada solo con una página local que imita sus
  resultados; si un buscador cambia su HTML o pide verificación, devuelve un error en vez de inventar.
- Un captcha o una verificación anti-robots la resuelves tú en la ventana visible.
- Detector de caras clásico con falsos positivos en `personas_max` (mejora prevista: MediaPipe).

## Licencia

MIT
