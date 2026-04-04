# ============================================================
# CORTANA JARVIS - main.py  (v2.0 - Claurst Integration)
# Asistente virtual con personalidad de Cortana (Halo)
# 19 herramientas de programación + LLM + Interfaz Web Futurista
# Multiplataforma: macOS / Windows / Linux
# ============================================================

import logging
import sys
import os
import threading
import webbrowser
import time
from colorama import init, Fore, Style
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

init(autoreset=True)
console = Console()

# ---- Logging ----
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    handlers=[
        logging.FileHandler("logs/cortana.log", encoding="utf-8"),
    ]
)

# ---- Telegram Notifier ----
try:
    from modules.telegram_notifier import send_response_to_telegram, telegram_notifier
    TELEGRAM_NOTIFIER_AVAILABLE = True
    print(f"{Fore.GREEN}[Sistema] Notificador de Telegram cargado{Style.RESET_ALL}")
except Exception as e:
    TELEGRAM_NOTIFIER_AVAILABLE = False
    print(f"{Fore.YELLOW}[Sistema] Notificador de Telegram no disponible: {e}{Style.RESET_ALL}")

# ---- Módulos de Cortana (core — siempre disponibles) ----
from modules.brain import pensar, limpiar_historial
from modules.hands import detectar_intencion
from modules.state import CortanaState
from modules.dream import dream_background

# ---- Módulos opcionales ----
# Voz (requiere edge-tts + pygame)
try:
    from modules.voice import hablar
    VOZ_DISPONIBLE = True
except ImportError as e:
    logging.warning(f"Módulo de voz no disponible: {e}")
    VOZ_DISPONIBLE = False
    def hablar(texto, **kwargs):
        pass

# Jarvis Engine (plugins opcionales)
try:
    from modules.jarvis_bridge import JarvisBridge
    jarvis = JarvisBridge(voice_func=hablar)
    JARVIS_DISPONIBLE = True
except ImportError as e:
    logging.warning(f"Jarvis Engine no disponible: {e}")
    JARVIS_DISPONIBLE = False
    jarvis = None


# ============================================================
# MAPA DE FRASES → PLUGINS DE JARVIS
# ============================================================
JARVIS_INTENCIONES = {
    "clima":              ("weather", ""),
    "tiempo en":          ("forecast", ""),
    "pronóstico":         ("forecast", ""),
    "busca en wikipedia": ("wiki_summary", ""),
    "qué es":             ("wiki", ""),
    "wikipedia":          ("wiki", ""),
    "noticias":           ("news", ""),
    "cuéntame un chiste": ("joke", ""),
    "chiste":             ("dadjoke", ""),
    "precio de bitcoin":  ("cryptotracker", "bitcoin"),
    "crypto":             ("cryptotracker", ""),
    "calcula ":           ("calculate", ""),
    "cuánto es":          ("evaluate", ""),
    "qué hora es":        ("clock", ""),
    "mi ip":              ("ip", ""),
    "traduce":            ("tell", ""),
    "velocidad de internet": ("speedtest", ""),
    "batería":            ("battery", ""),
    "genera contraseña":  ("generate", "password"),
    "dato curioso":       ("fact", ""),
    "genera un qr":       ("qr", ""),
    "info del sistema":   ("systeminfo", ""),
    "hacker news":        ("readhn", ""),
    "motívame":           ("motivate", ""),
    "frase del día":     ("quote", ""),
    "trivia":             ("trivia", ""),
    "cotización":        ("stock", ""),
}


def detectar_plugin_jarvis(texto: str) -> tuple:
    if not JARVIS_DISPONIBLE:
        return False, "", ""
    texto_lower = texto.lower()
    for frase, (plugin_name, args) in JARVIS_INTENCIONES.items():
        if frase in texto_lower:
            arg_extraido = texto_lower.replace(frase, "").strip()
            return True, plugin_name, arg_extraido if arg_extraido else args
    return False, "", ""


def mostrar_banner():
    console.print(Panel.fit(
        "[bold cyan]C O R T A N A[/bold cyan]\n"
        "[dim]Asistente Virtual Inteligente — v2.0 (Claurst Edition)[/dim]\n"
        "[dim cyan]Motor: 19 Tools + LLM Agent + Auto-Compact + Dream System[/dim cyan]\n"
        "[dim]--web (default) | --texto (terminal) | --voz (micrófono)[/dim]",
        border_style="cyan",
        title="[bold magenta]HALO UNSC AI[/bold magenta]"
    ))
    print()


def mostrar_ayuda():
    table = Table(title="[cyan]Habilidades de Cortana v2.0[/cyan]", border_style="cyan")
    table.add_column("Categoría", style="magenta")
    table.add_column("Ejemplos", style="white")
    table.add_row("💻 Programación",    "escribe código, crea archivos, edita funciones")
    table.add_row("🔧 Terminal",        "ejecuta comandos, instala dependencias, git")
    table.add_row("🔍 Búsqueda",        "grep en código, glob archivos, buscar en web")
    table.add_row("📂 Archivos",        "lee, crea, edita archivos con precisión quirúrgica")
    table.add_row("🌐 Web",             "busca en internet, descarga URLs, documentación")
    table.add_row("⚙️ Background",      "lanza tareas largas, servidores, compilaciones")
    table.add_row("🤖 Multi-agente",    "lanza workers paralelos para tareas complejas")
    table.add_row("🧠 Memoria",         "recuerda preferencias y contexto entre sesiones")
    table.add_row("🖥 Sistema",         "abre apps, uso de RAM/CPU/disco, carpetas")
    table.add_row("🔄 Comandos",        "ayuda | plugins | olvida todo | salir")
    console.print(table)
    print()


def procesar_texto(texto: str):
    """Pipeline de procesamiento para modo texto."""
    if not texto.strip():
        return True

    texto_lower = texto.lower().strip()

    if texto_lower in ["salir", "exit", "quit", "apágate", "hasta luego"]:
        dream_background()
        hablar("Entrando en modo de espera. Cuídate, Jefe.")
        print(f"{Fore.CYAN}[Cortana] Hasta la próxima, Jefe.{Style.RESET_ALL}")
        CortanaState.session_count += 1
        return False

    if texto_lower in ["ayuda", "help"]:
        mostrar_ayuda()
        return True

    if "olvida todo" in texto_lower:
        limpiar_historial()
        print(f"{Fore.CYAN}[Cortana] Historial limpio. Empezamos de cero.{Style.RESET_ALL}")
        return True

    if texto_lower == "estado":
        console.print(Panel(
            f"[cyan]Herramientas usadas:[/cyan] {CortanaState.total_tools_used}\n"
            f"[cyan]Tokens estimados:[/cyan] {CortanaState.estimated_tokens}\n"
            f"[cyan]Compactaciones:[/cyan] {CortanaState.compact_count}",
            title="[bold cyan]Estado[/bold cyan]", border_style="cyan"
        ))
        return True

    # Manos (control del SO)
    ejecutado_so, resultado_so = detectar_intencion(texto)
    if ejecutado_so:
        respuesta = pensar(texto, contexto_sistema=resultado_so)
        print(f"{Fore.CYAN}[Cortana] {respuesta}{Style.RESET_ALL}")
        hablar(respuesta)
        
        # Enviar respuesta a Telegram si está disponible
        if TELEGRAM_NOTIFIER_AVAILABLE:
            try:
                send_response_to_telegram(texto, respuesta)
            except Exception as e:
                print(f"{Fore.YELLOW}[Telegram] Error enviando respuesta: {e}{Style.RESET_ALL}")
        
        return True

    # Plugins de Jarvis
    encontrado, plugin_name, plugin_args = detectar_plugin_jarvis(texto)
    if encontrado:
        print(f"{Fore.MAGENTA}[Cortana] Activando módulo '{plugin_name}'...{Style.RESET_ALL}")
        exito, error = jarvis.ejecutar(plugin_name, plugin_args)
        if not exito and error:
            respuesta = pensar(texto, contexto_sistema=f"Error en plugin: {error}")
            print(f"{Fore.CYAN}[Cortana] {respuesta}{Style.RESET_ALL}")
        return True

    # LLM cerebro agente
    respuesta = pensar(texto)
    print(f"{Fore.CYAN}[Cortana] {respuesta}{Style.RESET_ALL}")
    hablar(respuesta)
    
    # Enviar respuesta a Telegram si está disponible
    if TELEGRAM_NOTIFIER_AVAILABLE:
        try:
            send_response_to_telegram(texto, respuesta)
        except Exception as e:
            print(f"{Fore.YELLOW}[Telegram] Error enviando respuesta: {e}{Style.RESET_ALL}")
    
    return True


# ============================================================
# MODOS DE EJECUCIÓN
# ============================================================

def modo_texto():
    """Modo interactivo por teclado."""
    console.print("[bold green]✓ MODO TEXTO ACTIVO[/bold green] — Escribe tu orden (o 'ayuda')\n")
    while True:
        try:
            texto = input(f"{Fore.WHITE}[Jefe] {Style.RESET_ALL}").strip()
            if not procesar_texto(texto):
                break
        except KeyboardInterrupt:
            print()
            dream_background()
            print(f"{Fore.CYAN}[Cortana] Sesión interrumpida. Hasta pronto.{Style.RESET_ALL}")
            break
        except EOFError:
            break


def modo_voz():
    """Modo con wake word y reconocimiento de voz."""
    try:
        from modules.listener import escuchar_wake_word, escuchar_comando
    except ImportError as e:
        console.print(f"[red]Modo voz no disponible: {e}[/red]")
        console.print("[yellow]Iniciando modo texto...[/yellow]\n")
        modo_texto()
        return

    console.print("[bold green]✓ MODO VOZ ACTIVO[/bold green] — Di 'CORTANA'\n")
    hablar("Cortana en línea. Di mi nombre para activarme, Jefe.")
    while True:
        try:
            escuchar_wake_word()
            texto_comando = escuchar_comando()
            if texto_comando:
                if not procesar_texto(texto_comando):
                    break
        except KeyboardInterrupt:
            print(f"\n{Fore.CYAN}[Cortana] Hasta pronto.{Style.RESET_ALL}")
            break
        except Exception as e:
            logging.error(f"Error en voz: {e}")


def modo_web(port=5000):
    """Modo interfaz web futurista."""
    from modules.web_server import arrancar_web, set_brain_func

    # Inyectar la función pensar y hablar al servidor web
    def pensar_y_hablar(texto):
        respuesta = pensar(texto)
        if VOZ_DISPONIBLE:
            threading.Thread(target=hablar, args=(respuesta,), daemon=True).start()
        return respuesta
        
    set_brain_func(pensar_y_hablar)

    console.print(f"[bold green]✓ MODO WEB ACTIVO[/bold green] — Interfaz en [cyan]http://localhost:{port}[/cyan]\n")

    # Abrir navegador después de un breve delay
    def _abrir_navegador():
        time.sleep(1.5)
        webbrowser.open(f"http://localhost:{port}")

    threading.Thread(target=_abrir_navegador, daemon=True).start()

    # Arrancar servidor Flask (bloquea este hilo)
    arrancar_web(host="0.0.0.0", port=port)


# ============================================================
# PUNTO DE ENTRADA
# ============================================================
if __name__ == "__main__":
    mostrar_banner()

    import platform
    console.print(f"[dim]Sistema: {platform.system()} {platform.release()} | Python {platform.python_version()}[/dim]")

    # Cargar plugins de Jarvis
    if JARVIS_DISPONIBLE:
        console.print("[dim]Cargando motor de plugins Jarvis...[/dim]")
        jarvis._cargar_plugins()
        console.print(f"[green]✓ {len(jarvis._plugins)} plugins Jarvis asimilados[/green]")
    else:
        console.print("[yellow]⚠ Motor Jarvis no disponible[/yellow]")

    console.print(f"[green]✓ 19 herramientas de programación cargadas (Claurst Edition)[/green]")
    console.print(f"[dim]Modelo: DeepSeek | Auto-Compact: On | Dream System: On[/dim]\n")

    # Telegram Bot (hilo separado)
    try:
        from modules.telegram_bot import arrancar_telegram
        telegram_thread = threading.Thread(target=arrancar_telegram, args=(procesar_texto,), daemon=True)
        telegram_thread.start()
        console.print("[green]✓ Telegram Bot arrancado[/green]")
    except Exception as e:
        console.print(f"[yellow]⚠ Telegram: {e}[/yellow]")

    # Dream System Daemon
    def _daemon_sueno():
        import time as t
        from modules.dream import run_auto_dream
        while True:
            t.sleep(120)
            if not CortanaState.is_thinking and not CortanaState.is_dreaming:
                try:
                    run_auto_dream()
                except Exception:
                    pass
            t.sleep(300)

    threading.Thread(target=_daemon_sueno, daemon=True).start()
    CortanaState.session_count += 1

    # Selección de modo
    if "--texto" in sys.argv:
        modo_texto()
    elif "--voz" in sys.argv:
        modo_voz()
    else:
        # Por defecto: modo web (interfaz futurista)
        port = 5000
        for arg in sys.argv[1:]:
            if arg.startswith("--port="):
                try:
                    port = int(arg.split("=")[1])
                except ValueError:
                    pass
        modo_web(port=port)
