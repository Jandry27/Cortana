# ============================================================
# CORTANA JARVIS - modules/hands.py
# Módulo de las Manos: Control del Sistema Operativo
# ============================================================

import os
import subprocess
import logging
import psutil
import webbrowser
from pathlib import Path

logger = logging.getLogger("cortana.hands")


# El mapa se construye despues de definir las funciones (ver _build_intenciones)
INTENCIONES: dict = {}


def _build_intenciones():
    """Construye el mapa de intenciones una vez que las funciones están definidas."""
    global INTENCIONES
    INTENCIONES = {
        "abre chrome":          lambda: abrir_app("chrome"),
        "abre google chrome":   lambda: abrir_app("chrome"),
        "abre firefox":         lambda: abrir_app("firefox"),
        "abre edge":            lambda: abrir_app("msedge"),
        "abre descargas":       lambda: abrir_carpeta("downloads"),
        "abre documentos":      lambda: abrir_carpeta("documents"),
        "abre escritorio":      lambda: abrir_carpeta("desktop"),
        "abre imágenes":        lambda: abrir_carpeta("pictures"),
        "abre música":          lambda: abrir_carpeta("music"),
        "abre el bloc de notas": lambda: abrir_app("notepad"),
        "abre notepad":          lambda: abrir_app("notepad"),
        "abre calculadora":      lambda: abrir_app("calc"),
        "abre la calculadora":   lambda: abrir_app("calc"),
        "abre el explorador":    lambda: abrir_carpeta(""),
        "abre el administrador de tareas": lambda: abrir_app("taskmgr"),
        "abre paint":            lambda: abrir_app("mspaint"),
        "abre word":             lambda: abrir_app("winword"),
        "abre excel":            lambda: abrir_app("excel"),
        "busca en google":       buscar_google,
        "busca":                 buscar_google,
        "apaga el equipo":       lambda: apagar(accion="shutdown"),
        "apaga la computadora":  lambda: apagar(accion="shutdown"),
        "reinicia el equipo":    lambda: apagar(accion="restart"),
        "cierra todo":           cerrar_todas_ventanas,
        "uso de cpu":            lambda: info_sistema("cpu"),
        "uso de memoria":        lambda: info_sistema("ram"),
        "uso de ram":            lambda: info_sistema("ram"),
        "espacio en disco":      lambda: info_sistema("disk"),
    }


def detectar_intencion(texto: str) -> tuple[bool, str]:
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
                # Algunas funciones necesitan el texto completo como argumento
                if funcion.__code__.co_argcount > 0 and clave in ["busca en google", "busca"]:
                    # Extraer el término de búsqueda después de la palabra clave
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
# FUNCIONES DE ACCIÓN
# ============================================================

def abrir_app(nombre_app: str) -> str:
    """Abre una aplicación por nombre."""
    try:
        subprocess.Popen(nombre_app, shell=True)
        return f"Aplicación '{nombre_app}' iniciada."
    except Exception as e:
        return f"No pude abrir '{nombre_app}': {e}"


def abrir_carpeta(carpeta: str) -> str:
    """Abre una carpeta del sistema en el Explorador."""
    rutas = {
        "downloads":  Path.home() / "Downloads",
        "documents":  Path.home() / "Documents",
        "desktop":    Path.home() / "Desktop",
        "pictures":   Path.home() / "Pictures",
        "music":      Path.home() / "Music",
        "":           Path.home(),  # Carpeta home
    }
    ruta = rutas.get(carpeta, Path(carpeta))
    if ruta.exists():
        os.startfile(str(ruta))
        return f"Carpeta '{ruta.name or 'inicio'}' abierta."
    return f"No encontré la carpeta '{carpeta}'."


def buscar_google(termino: str) -> str:
    """Realiza una búsqueda en Google."""
    if not termino:
        return "No especificaste qué buscar, Jefe."
    url = f"https://www.google.com/search?q={termino.replace(' ', '+')}"
    webbrowser.open(url)
    return f"Búsqueda de '{termino}' abierta en el navegador."


def apagar(accion: str = "shutdown") -> str:
    """Apaga o reinicia el equipo."""
    if accion == "shutdown":
        subprocess.run(["shutdown", "/s", "/t", "10"], shell=True)
        return "El equipo se apagará en 10 segundos. Puedes cancelarlo con 'shutdown /a'."
    elif accion == "restart":
        subprocess.run(["shutdown", "/r", "/t", "10"], shell=True)
        return "El equipo se reiniciará en 10 segundos."
    return "Acción no reconocida."


def cerrar_todas_ventanas() -> str:
    """Minimiza todas las ventanas (Win+D)."""
    import pyautogui
    pyautogui.hotkey("win", "d")
    return "Ventanas minimizadas."


def info_sistema(tipo: str) -> str:
    """Retorna información del estado del sistema."""
    if tipo == "cpu":
        uso = psutil.cpu_percent(interval=1)
        return f"Uso de CPU: {uso}%"
    elif tipo == "ram":
        mem = psutil.virtual_memory()
        return f"RAM: {mem.percent}% usada ({mem.used // (1024**2)} MB de {mem.total // (1024**2)} MB)"
    elif tipo == "disk":
        disco = psutil.disk_usage("C:\\")
        libre = disco.free // (1024**3)
        total = disco.total // (1024**3)
        return f"Disco C: {libre} GB libres de {total} GB totales."
    return "Tipo de información no reconocido."
