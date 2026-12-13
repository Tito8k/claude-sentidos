#!/usr/bin/env bash
# Instalador macOS: crea el entorno, instala y registra el servidor en Claude Code.
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -e .
.venv/bin/python -m playwright install chromium   # navegador para IA (~150 MB, una vez)
echo "Probando…"; .venv/bin/python pruebas/prueba_rapida.py || true
.venv/bin/python pruebas/prueba_navegador.py || true
if command -v claude >/dev/null; then
  claude mcp add sentidos -- "$PWD/.venv/bin/sentidos" && echo "✅ Registrado en Claude Code como «sentidos»"
else
  echo "Registra el servidor en tu cliente MCP con:  $PWD/.venv/bin/sentidos"
fi
