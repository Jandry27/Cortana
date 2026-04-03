# ============================================================
# CORTANA JARVIS - main.py  (v2.0 - Integración Jarvis Engine)
# Asistente virtual con personalidad de Cortana (Halo)
# Motor de 150+ plugins de Jarvis + LLM + Voz edge-tts + STT Whisper
# ============================================================

import logging
import sys
import os
import threading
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

# ---- Módulos de Cortana ----
from modules.voice import hablar
from modules.brain import pensar, limpiar_historial
from modules.hands import detectar_intencion
from modules.jarvis_bridge import JarvisBridge

# ---- Motor de Jarvis ----
jarvis = JarvisBridge(voice_func=hablar)


# ============================================================
# MAPA DE FRASES → PLUGINS DE JARVIS
# Cortana detecta la intención y llama al plugin correcto
# ============================================================
JARVIS_INTENCIONES = {
    # Clima
    "clima":              ("weather", ""),
    "tiempo en":          ("forecast", ""),
    "pronóstico":         ("forecast", ""),
    # Wikipedia
    "busca en wikipedia": ("wiki_summary", ""),
    "qué es":             ("wiki", ""),
    "wikipedia":          ("wiki", ""),
    "resumen de":         ("wiki_summary", ""),
    # Noticias
    "noticias":           ("news", ""),
    # Chiste
    "cuéntame un chiste": ("joke", ""),
    "dime un chiste":     ("joke", ""),
    "chiste":             ("dadjoke", ""),
    # Crypto
    "precio de bitcoin":  ("cryptotracker", "bitcoin"),
    "precio de ethereum": ("cryptotracker", "ethereum"),
    "crypto":             ("cryptotracker", ""),
    # Calculadora
    "calcula ":           ("calculate", ""),
    "cuánto es":          ("evaluate", ""),
    # Hora
    "qué hora es":        ("clock", ""),
    "hora actual":        ("clock", ""),
    # IP
    "mi ip":              ("ip", ""),
    "dirección ip":       ("ip", ""),
    # BMI
    "calcula mi bmi":     ("bmi", ""),
    "índice de masa":     ("bmi", ""),
    # Traductor
    "traduce":            ("tell", ""),
    # Velocidad internet
    "velocidad de internet": ("speedtest", ""),
    "test de velocidad":  ("speedtest", ""),
    # Batería
    "batería":            ("battery", ""),
    "nivel de batería":   ("battery", ""),
    # Datos de país
    "información de":     ("countryinfo", ""),
    # Tareas
    "mis tareas":         ("tasks", ""),
    "agregar tarea":      ("tasks", ""),
    # Contraseña
    "genera contraseña":  ("generate", "password"),
    "contraseña aleatoria": ("generate", "password"),
    # Dado
    "tira el dado":       ("coin", ""),
    "lanza el dado":      ("coin", ""),
    # Dato aleatorio
    "dato curioso":       ("fact", ""),
    "dime algo curioso":  ("fact", ""),
    # Código QR
    "genera un qr":       ("qr", ""),
    "código qr":          ("qr", ""),
    # Informacion sistema
    "informacion del sistema": ("systeminfo", ""),
    "info del sistema":   ("systeminfo", ""),
    # Numero pi
    "dígitos de pi":     ("pi", ""),
    # Wikipedia busqueda directa
    "busca wikipedia":   ("wiki", ""),
    # Hackernews
    "hacker news":        ("readhn", ""),
    "noticias de tecnología": ("readhn", ""),
    # Motivacion
    "motívame":           ("motivate", ""),
    "necesito motivación": ("motivate", ""),
    # Cita
    "frase del día":     ("quote", ""),
    "dime una frase":     ("quote", ""),
    # Trivia
    "trivia":             ("trivia", ""),
    "pregúntame algo":   ("trivia", ""),
    # Stock
    "precio de accion":  ("stock", ""),
    "cotización":        ("stock", ""),
}


def detectar_plugin_jarvis(texto: str) -> tuple[bool, str, str]:
    """
    Busca si el texto coincide con un plugin de Jarvis.
    Returns: (encontrado, nombre_plugin, args)
    """
    texto_lower = texto.lower()
    for frase, (plugin_name, args) in JARVIS_INTENCIONES.items():
        if frase in texto_lower:
            # Extraer argumentos del texto (lo que sigue después de la frase clave)
            arg_extraido = texto_lower.replace(frase, "").strip()
            final_args = arg_extraido if arg_extraido else args
            return True, plugin_name, final_args
    return False, "", ""


def mostrar_banner():
    console.print(Panel.fit(
        "[bold cyan]C O R T A N A[/bold cyan]\n"
        "[dim]Asistente Virtual Inteligente — v2.0[/dim]\n"
        "[dim cyan]Motor: Jarvis Engine + LLM + Whisper STT + edge-tts[/dim cyan]\n"
        "[dim]Modo texto: escribe tu orden | Modo voz: di 'CORTANA'[/dim]",
        border_style="cyan",
        title="[bold magenta]HALO UNSC AI[/bold magenta]"
    ))
    print()


def mostrar_ayuda():
    """Muestra tabla de habilidades disponibles."""
    table = Table(title="[cyan]Habilidades de Cortana[/cyan]", border_style="cyan")
    table.add_column("Categoría", style="magenta")
    table.add_column("Ejemplos de órdenes", style="white")

    table.add_row("🌤 Clima",         "clima | pronóstico | tiempo en Quito")
    table.add_row("📖 Wikipedia",     "qué es Python | resumen de Halo | wikipedia Einstein")
    table.add_row("📰 Noticias",      "noticias")
    table.add_row("😂 Chistes",       "cuéntame un chiste | dime un chiste")
    table.add_row("₿ Crypto",         "precio de bitcoin | crypto")
    table.add_row("🔢 Calculadora",   "calcula 25 * 4 | cuánto es 100/3")
    table.add_row("🕐 Hora",          "qué hora es")
    table.add_row("🌐 IP / Red",      "mi ip | velocidad de internet")
    table.add_row("🏥 Salud",         "calcula mi bmi")
    table.add_row("🌍 Traductor",     "traduce Hello al español")
    table.add_row("🔐 Contraseñas",   "genera contraseña | contraseña aleatoria")
    table.add_row("🎲 Dados",         "tira el dado")
    table.add_row("💡 Curiosidades",  "dato curioso | dime algo curioso")
    table.add_row("🖥 Sistema",       "abre Chrome | uso de ram | espacio en disco")
    table.add_row("📱 QR",           "genera un qr")
    table.add_row("🤖 Libre (LLM)",  "Cualquier pregunta general")
    table.add_row("🔄 Comandos",      "ayuda | plugins | olvida todo | salir")

    console.print(table)
    print()


def listar_plugins():
    """Muestra todos los plugins disponibles de Jarvis."""
    plugins = jarvis.listar_plugins()
    console.print(f"\n[cyan]Plugins disponibles de Jarvis ({len(plugins)} total):[/cyan]")
    cols = 4
    for i in range(0, len(plugins), cols):
        fila = plugins[i:i+cols]
        print("  " + "  |  ".join(f"{p:<22}" for p in fila))
    print()


def procesar_texto(texto: str):
    """
    Pipeline de procesamiento de un comando:
    1. Comandos especiales (ayuda, plugins, salir...)
    2. Habilidades del sistema operativo (manos)
    3. Plugins de Jarvis (habilidades extendidas)
    4. LLM (cerebro — todo lo demás)
    """
    if not texto.strip():
        return True

    texto_lower = texto.lower().strip()

    # ---- Comandos internos ----
    if texto_lower in ["salir", "exit", "quit", "apágate", "hasta luego"]:
        hablar("Entrando en modo de espera. Cuídate, Jefe.")
        print(f"{Fore.CYAN}[Cortana] Hasta la próxima, Jefe.{Style.RESET_ALL}")
        return False  # Señal de salida

    if texto_lower in ["ayuda", "help", "qué puedes hacer", "que puedes hacer"]:
        mostrar_ayuda()
        hablar("Muéstro en pantalla mis habilidades, Jefe.")
        return True

    if texto_lower in ["plugins", "lista de plugins", "habilidades jarvis"]:
        listar_plugins()
        hablar("Lista de plugins mostrada en pantalla, Jefe.")
        return True

    if "olvida todo" in texto_lower or "reinicia conversación" in texto_lower:
        limpiar_historial()
        hablar("Historial limpio, Jefe. Empezamos de cero.")
        return True

    # ---- 1. Manos: control del SO ----
    ejecutado_so, resultado_so = detectar_intencion(texto)
    if ejecutado_so:
        respuesta = pensar(texto, contexto_sistema=resultado_so)
        print(f"{Fore.CYAN}[Cortana] {respuesta}{Style.RESET_ALL}")
        hablar(respuesta)
        return True

    # ---- 2. Plugins de Jarvis ----
    encontrado, plugin_name, plugin_args = detectar_plugin_jarvis(texto)
    if encontrado:
        print(f"{Fore.MAGENTA}[Cortana] Activando módulo '{plugin_name}'...{Style.RESET_ALL}")
        hablar(f"Activando módulo {plugin_name.replace('_', ' ')}, Jefe.")
        exito, error = jarvis.ejecutar(plugin_name, plugin_args)
        if not exito and error:
            respuesta = pensar(texto, contexto_sistema=f"Error en plugin: {error}")
            print(f"{Fore.CYAN}[Cortana] {respuesta}{Style.RESET_ALL}")
            hablar(respuesta)
        return True

    # ---- 3. LLM: cerebro general ----
    respuesta = pensar(texto)
    print(f"{Fore.CYAN}[Cortana] {respuesta}{Style.RESET_ALL}")
    hablar(respuesta)
    return True


# ============================================================
# MODOS DE EJECUCIÓN
# ============================================================

def modo_texto():
    """Modo interactivo por teclado."""
    console.print("[bold green]✓ MODO TEXTO ACTIVO[/bold green] — Escribe tu orden (o 'ayuda')\n")
    hablar("Cortana en línea. Listo para recibir órdenes, Jefe.")

    while True:
        try:
            texto = input(f"{Fore.WHITE}[Jefe] {Style.RESET_ALL}").strip()
            continuar = procesar_texto(texto)
            if not continuar:
                break
        except KeyboardInterrupt:
            print()
            hablar("Sesión interrumpida. Hasta pronto, Jefe.")
            break
        except EOFError:
            break


def modo_voz():
    """Modo principal con wake word y reconocimiento de voz."""
    from modules.listener import escuchar_wake_word, escuchar_comando

    console.print("[bold green]✓ MODO VOZ ACTIVO[/bold green] — Di 'CORTANA' para activarme\n")
    hablar("Cortana en línea. Di mi nombre para activarme, Jefe.")

    while True:
        try:
            escuchar_wake_word()
            texto_comando = escuchar_comando()
            if texto_comando:
                continuar = procesar_texto(texto_comando)
                if not continuar:
                    break
        except KeyboardInterrupt:
            print(f"\n{Fore.CYAN}[Cortana] Hasta pronto, Jefe.{Style.RESET_ALL}")
            hablar("Hasta pronto, Jefe.")
            break
        except Exception as e:
            logging.error(f"Error en loop de voz: {e}")


# ============================================================
# PUNTO DE ENTRADA
# ============================================================
if __name__ == "__main__":
    mostrar_banner()

    # Precargar plugins de Jarvis en background
    console.print("[dim]Cargando motor de plugins... (C.O.R.A)[/dim]")
    jarvis._cargar_plugins()
    n_plugins = len(jarvis._plugins)
    console.print(f"[green]✓ {n_plugins} plugins de Jarvis asimilados[/green]")
    console.print(f"[dim]Tip: Usando modelo DeepSeek + Oídos Whisper[/dim]\n")

    # Arrancar Telegram Bot (hilo separado)
    from modules.telegram_bot import arrancar_telegram
    telegram_thread = threading.Thread(target=arrancar_telegram, args=(procesar_texto,), daemon=True)
    telegram_thread.start()

    # Arrancar KAIROS/Dream System Daemon (hilo separado)
    def _iniciar_daemon_sueno():
        import time
        from modules.dream import run_auto_dream
        from modules.state import CortanaState
        while True:
            time.sleep(60) # Cada 60 segundos verifica
            if not CortanaState.is_thinking: 
                try: 
                    run_auto_dream()
                except Exception: 
                    pass
            time.sleep(240) # Si verificó o soñó, descansa 4 mins antes de sondear
            
    sueno_thread = threading.Thread(target=_iniciar_daemon_sueno, daemon=True)
    sueno_thread.start()

    # Selección de modo por argumento y arrancar Hilo de Inteligencia
    if len(sys.argv) > 1 and sys.argv[1] == "--texto":
        cerebro_thread = threading.Thread(target=modo_texto, daemon=True)
        cerebro_thread.start()
    else:
        console.print(f"[dim cyan]Tip: Usa 'python main.py --texto' para hablar sin micrófono[/dim cyan]\n")
        cerebro_thread = threading.Thread(target=modo_voz, daemon=True)
        cerebro_thread.start()

    # Arrancar Interfaz Gráfica Visual (hilo principal requerido por Pygame)
    from modules.gui import CortanaGUI
    print(f"{Fore.CYAN}[Sistema] Arrancando interfaz táctica C.O.R.A...{Style.RESET_ALL}")
    gui = CortanaGUI()
    gui.run()
