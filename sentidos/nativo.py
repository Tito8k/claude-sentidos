"""Herramientas nativas de macOS (Swift compilado una vez y cacheado) y ffmpeg."""
import json
import os
import shutil
import subprocess

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.expanduser(os.environ.get("SENTIDOS_CACHE", "~/.cache/claude-sentidos"))


def binario(nombre: str) -> str:
    """Compila sentidos/swift/<nombre>.swift la primera vez (≈2 s) y devuelve la ruta del ejecutable."""
    os.makedirs(CACHE, exist_ok=True)
    fuente = os.path.join(AQUI, "swift", nombre + ".swift")
    exe = os.path.join(CACHE, nombre)
    if not os.path.exists(exe) or os.path.getmtime(exe) < max(os.path.getmtime(fuente), os.path.getmtime(os.path.join(AQUI, "swift", "Info.plist"))):
        plist = os.path.join(AQUI, "swift", "Info.plist")                  # incrustado: permite pedir permisos (voz, micrófono)
        r = subprocess.run(["swiftc", "-O", fuente, "-o", exe, "-Xlinker", "-sectcreate", "-Xlinker", "__TEXT",
                            "-Xlinker", "__info_plist", "-Xlinker", plist], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("no compiló %s: %s" % (nombre, r.stderr[-800:]))
    return exe


def ejecutar_json(nombre: str, *args: str, timeout: int = 300) -> dict:
    r = subprocess.run([binario(nombre), *args], capture_output=True, text=True, timeout=timeout)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        return {"error": (r.stdout + r.stderr)[-800:]}


def ffmpeg() -> str:
    """ffmpeg: variable SENTIDOS_FFMPEG, el del PATH o ~/.local/bin/ffmpeg."""
    for c in (os.environ.get("SENTIDOS_FFMPEG"), shutil.which("ffmpeg"), os.path.expanduser("~/.local/bin/ffmpeg")):
        if c and os.path.exists(c):
            return c
    raise RuntimeError("falta ffmpeg: instálalo (brew install ffmpeg) o define SENTIDOS_FFMPEG=/ruta/ffmpeg")
