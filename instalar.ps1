# Instalador Windows (PowerShell): crea el entorno, instala y registra el servidor en Claude Code.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -q --upgrade pip
.\.venv\Scripts\python.exe -m pip install -q -e .
.\.venv\Scripts\python.exe -m playwright install chromium
Write-Host "Probando..."; .\.venv\Scripts\python.exe pruebas\prueba_rapida.py
.\.venv\Scripts\python.exe pruebas\prueba_navegador.py
$exe = Join-Path $PWD ".venv\Scripts\sentidos.exe"
if (Get-Command claude -ErrorAction SilentlyContinue) {
  claude mcp add sentidos -- "$exe"; Write-Host "Registrado en Claude Code como 'sentidos'"
} else {
  Write-Host "Registra el servidor en tu cliente MCP con: $exe"
}
