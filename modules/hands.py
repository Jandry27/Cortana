# ============================================================
# CORTANA JARVIS - modules/hands.py
# Módulo de las Manos: Control del Sistema Operativo
# v2.0 — Multiplataforma (macOS / Linux / Windows)
# ============================================================

import os
import subprocess
import logging
import platform
import webbrowser
from pathlib import Path

logger = logging.getLogger("cortana.hands")

# Detectar SO
_SISTEMA = platform.system()  # "Darwin" (macOS), "Linux", "Windows"

# El mapa se construye despues de definir las funciones
INTENCIONES: dict = {}


def _build_intenciones():
    """Construye el mapa de intenciones una vez que las funciones están definidas."""
    global INTENCIONES
    INTENCIONES = {
        "abre chrome":          lambda: abrir_app("chrome"),
        "abre google chrome":   lambda: abrir_app("chrome"),
        "abre firefox":         lambda: abrir_app("firefox"),
        "abre safari":          lambda: abrir_app("safari"),
        "abre edge":            lambda: abrir_app("edge"),
        "abre descargas":       lambda: abrir_carpeta("downloads"),
        "abre documentos":      lambda: abrir_carpeta("documents"),
        "abre escritorio":      lambda: abrir_carpeta("desktop"),
        "abre imágenes":        lambda: abrir_carpeta("pictures"),
        "abre música":          lambda: abrir_carpeta("music"),
        "abre el bloc de notas": lambda: abrir_app("notepad"),
        "abre notepad":          lambda: abrir_app("notepad"),
        "abre terminal":         lambda: abrir_app("terminal"),
        "abre calculadora":      lambda: abrir_app("calc"),
        "abre la calculadora":   lambda: abrir_app("calc"),
        "abre el explorador":    lambda: abrir_carpeta(""),
        "abre finder":           lambda: abrir_carpeta(""),
        "abre youtube":          lambda: webbrowser.open("https://www.youtube.com") or "Abriendo YouTube.",
        "busca en google":       buscar_google,
        "busca":                 buscar_google,
        "apaga el equipo":       lambda: apagar(accion="shutdown"),
        "apaga la computadora":  lambda: apagar(accion="shutdown"),
        "reinicia el equipo":    lambda: apagar(accion="restart"),
        "uso de cpu":            lambda: info_sistema("cpu"),
        "uso de memoria":        lambda: info_sistema("ram"),
        "uso de ram":            lambda: info_sistema("ram"),
        "espacio en disco":      lambda: info_sistema("disk"),
    }


def detectar_intencion(texto: str) -> tuple:
    """
    Analiza el texto y ejecuta la acción del sistema si corresponde.

    Returns:
        (ejecutado: bool, resultado: str)
    """
    if not INTENCIONES:
        _build_intenciones()

    texto_lower = texto.lower().strip()

    for clave, funcion in INTENCIONES.items():
        if clave in texto_lower:
            try:
                if funcion.__code__.co_argcount > 0 and clave in ["busca en google", "busca"]:
                    termino = texto_lower.replace(clave, "").strip()
                    resultado = buscar_google(termino)
                else:
                    resultado = funcion()
                return True, resultado or "Hecho."
            except Exception as e:
                logger.error(f"Error ejecutando acción '{clave}': {e}")
                return True, f"Hubo un error al ejecutar esa acción: {e}"

    return False, ""


# ============================================================
# FUNCIONES DE ACCIÓN — MULTIPLATAFORMA
# ============================================================

# Mapeo de nombres amigables a nombres de aplicaciones por SO
_APP_MAP = {
    "Darwin": {  # macOS
        "chrome": "Google Chrome",
        "firefox": "Firefox",
        "safari": "Safari",
        "edge": "Microsoft Edge",
        "notepad": "TextEdit",
        "calc": "Calculator",
        "terminal": "Terminal",
        "paint": "Preview",
        "word": "Microsoft Word",
        "excel": "Microsoft Excel",
    },
    "Windows": {
        "chrome": "chrome",
        "firefox": "firefox",
        "edge": "msedge",
        "notepad": "notepad",
        "calc": "calc",
        "terminal": "cmd",
        "paint": "mspaint",
        "word": "winword",
        "excel": "excel",
    },
    "Linux": {
        "chrome": "google-chrome",
        "firefox": "firefox",
        "notepad": "gedit",
        "calc": "gnome-calculator",
        "terminal": "gnome-terminal",
    },
}


def abrir_app(nombre_app: str) -> str:
    """Abre una aplicación por nombre (multiplataforma)."""
    try:
        apps = _APP_MAP.get(_SISTEMA, _APP_MAP["Linux"])
        app_real = apps.get(nombre_app, nombre_app)

        if _SISTEMA == "Darwin":
            subprocess.Popen(["open", "-a", app_real])
        elif _SISTEMA == "Windows":
            subprocess.Popen(app_real, shell=True)
        else:  # Linux
            subprocess.Popen([app_real])

        return f"Aplicación '{app_real}' iniciada."
    except Exception as e:
        return f"No pude abrir '{nombre_app}': {e}"


def abrir_carpeta(carpeta: str) -> str:
    """Abre una carpeta del sistema (multiplataforma)."""
    rutas = {
        "downloads":  Path.home() / "Downloads",
        "documents":  Path.home() / "Documents",
        "desktop":    Path.home() / "Desktop",
        "pictures":   Path.home() / "Pictures",
        "music":      Path.home() / "Music",
        "":           Path.home(),
    }
    ruta = rutas.get(carpeta, Path(carpeta))

    if not ruta.exists():
        return f"No encontré la carpeta '{carpeta}'."

    try:
        if _SISTEMA == "Darwin":
            subprocess.Popen(["open", str(ruta)])
        elif _SISTEMA == "Windows":
            os.startfile(str(ruta))
        else:
            subprocess.Popen(["xdg-open", str(ruta)])
        return f"Carpeta '{ruta.name or 'inicio'}' abierta."
    except Exception as e:
        return f"Error abriendo carpeta: {e}"


def buscar_google(termino: str) -> str:
    """Realiza una búsqueda en Google."""
    if not termino:
        return "No especificaste qué buscar, Jefe."
    url = f"https://www.google.com/search?q={termino.replace(' ', '+')}"
    webbrowser.open(url)
    return f"Búsqueda de '{termino}' abierta en el navegador."


def abrir_apple_music(playlist: str = "") -> str:
    """Abre Apple Music web player con una playlist específica."""
    base_url = "https://music.apple.com"
    
    # Map of playlists to their Apple Music URLs
    playlists_map = {
        "todo": "https://music.apple.com/us/playlist/focus/pl.5ee833eb4c294c8bb7c273b2a43f9d6c",
        "focus": "https://music.apple.com/us/playlist/focus/pl.5ee833eb4c294c8bb7c273b2a43f9d6c",
        "work": "https://music.apple.com/us/playlist/work/pl.0e2b8c0c5b8f4c3e9c7b8a6d5f4e3c2b",
        "study": "https://music.apple.com/us/playlist/study/pl.7d8c6b5a4c3b2a1f9e8d7c6b5a4f3e2d",
        "chill": "https://music.apple.com/us/playlist/chill/pl.6d5c4b3a2f1e0d9c8b7a6f5e4d3c2b1a",
        "workout": "https://music.apple.com/us/playlist/workout/pl.1a0b9c8d7e6f5a4b3c2d1e0f9a8b7c6",
        "party": "https://music.apple.com/us/playlist/party/pl.4d3c2b1a0f9e8d7c6b5a4f3e2d1c0b9",
        "": base_url,  # Default homepage
    }
    
    playlist_lower = playlist.lower().strip()
    
    if playlist_lower in playlists_map:
        url = playlists_map[playlist_lower]
    else:
        # If playlist not found, search for it
        url = f"{base_url}/search?term={playlist.replace(' ', '%20')}%20playlist"
    
    webbrowser.open(url)
    
    if playlist:
        return f"Apple Music abierto con la playlist '{playlist}'."
    else:
        return "Apple Music abierto en el navegador."


def apagar(accion: str = "shutdown") -> str:
    """Apaga o reinicia el equipo (multiplataforma)."""
    try:
        if _SISTEMA == "Darwin":
            if accion == "shutdown":
                subprocess.run(["sudo", "shutdown", "-h", "+1"], check=False)
                return "El Mac se apagará en 1 minuto. Cancela con 'sudo killall shutdown'."
            elif accion == "restart":
                subprocess.run(["sudo", "shutdown", "-r", "+1"], check=False)
                return "El Mac se reiniciará en 1 minuto."
        elif _SISTEMA == "Windows":
            if accion == "shutdown":
                subprocess.run(["shutdown", "/s", "/t", "10"], shell=True)
                return "El equipo se apagará en 10 segundos. Cancela con 'shutdown /a'."
            elif accion == "restart":
                subprocess.run(["shutdown", "/r", "/t", "10"], shell=True)
                return "El equipo se reiniciará en 10 segundos."
        else:  # Linux
            if accion == "shutdown":
                subprocess.run(["shutdown", "+1"], check=False)
                return "El sistema se apagará en 1 minuto."
            elif accion == "restart":
                subprocess.run(["reboot"], check=False)
                return "El sistema se reiniciará."
    except Exception as e:
        return f"Error: {e}"
    return "Acción no reconocida."


def info_sistema(tipo: str) -> str:
    """Retorna información del estado del sistema (multiplataforma)."""
    try:
        import psutil
    except ImportError:
        return "Módulo psutil no disponible. Instala con: pip install psutil"

    if tipo == "cpu":
        uso = psutil.cpu_percent(interval=1)
        return f"Uso de CPU: {uso}%"
    elif tipo == "ram":
        mem = psutil.virtual_memory()
        return f"RAM: {mem.percent}% usada ({mem.used // (1024**2)} MB de {mem.total // (1024**2)} MB)"
    elif tipo == "disk":
        # Multiplataforma: usar "/" en Unix, "C:\\" en Windows
        disk_path = "C:\\" if _SISTEMA == "Windows" else "/"
        disco = psutil.disk_usage(disk_path)
        libre = disco.free // (1024**3)
        total = disco.total // (1024**3)
        return f"Disco: {libre} GB libres de {total} GB totales."
    return "Tipo de información no reconocido."
