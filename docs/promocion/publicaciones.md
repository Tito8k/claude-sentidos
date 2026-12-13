# Textos de lanzamiento (borradores: se publican solo con aprobación)

Enlace: https://github.com/<usuario>/claude-sentidos

## Hacker News (Show HN) — en inglés
**Title:** Show HN: claude-sentidos – local eyes, ears and a token-efficient browser for Claude (MCP)

**Text:**
I built an MCP server that gives Claude (or any MCP client) cheap "eyes and ears". Heavy lifting runs locally —
Whisper for speech, Apple Vision/RapidOCR, OpenCV for diffs, motion, scene cuts and keyframes — and the model gets
compact JSON plus one contact sheet instead of hundreds of frames.

Benchmark on a 3-minute NASA interview (public domain, official subtitles as reference): two independent judge agents
answered 24/24 questions with the sentidos output (2,640 input tokens) vs 4/24 with 12 full-size frames (14,748 tokens);
exact McNemar p = 1.9e-6. Native 1-fps video ingestion would be ~54k tokens. WER ≈ 5% fully offline.

It also ships an AI browser: pages arrive as exact text plus a numbered index of links/buttons/fields, the model
acts by number (click 7) and then gets only what changed; you log in once per site in its own persistent profile (it
never reads other browsers' cookies or types passwords). Plus parallel web search (up to 10 queries at once).

macOS + Windows, MIT. Limitations are listed honestly in benchmark/README.md (n is small: one video, English, one speaker).
Feedback welcome — especially harder benchmarks.

## Reddit r/ClaudeAI y r/LocalLLaMA — en inglés
**Title:** I gave Claude local eyes & ears via MCP: 24/24 vs 4/24 on a video QA test, with ~20× fewer tokens

Body: same as HN, plus install: `git clone … && ./instalar.sh` (macOS) or `instalar.ps1` (Windows), which registers it in
Claude Code with `claude mcp add`. Benchmark is reproducible: `python benchmark/descargar_datos.py && python benchmark/medir.py`.

## X / Twitter — en español
Le di a Claude ojos, oídos y un navegador propio 👁️👂🌐
claude-sentidos: servidor MCP que analiza imagen, voz y vídeo en tu equipo y le pasa solo lo esencial.
📊 24/24 vs 4/24 respuestas · ~20× menos tokens que vídeo nativo · 100 % local · macOS y Windows · MIT
<enlace> (adjuntar docs/benchmark.png)

## LinkedIn — en español
Publiqué claude-sentidos, un servidor MCP de código abierto que le da a los asistentes de IA «ojos y oídos» baratos:
la transcripción, el OCR, el análisis de movimiento y la selección de fotogramas se hacen en local, y el modelo recibe
un resumen compacto. En un benchmark reproducible con una entrevista de NASA, dos jurados independientes acertaron
24/24 preguntas con 2 640 tokens, frente a 4/24 con 14 748 tokens mirando fotogramas. Código y método: <enlace>

## Otros lugares para listarlo (gratis)
- awesome-mcp-servers (PR al README de la lista)
- mcp.so / smithery.ai / glama.ai (directorios de servidores MCP)
- Topics del repo: mcp, model-context-protocol, claude, claude-code, computer-vision, ocr, speech-to-text, whisper, video-understanding, accessibility
